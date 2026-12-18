"use strict";

window.AetherSpeech = (() => {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;

  function attachRecognition(button, input, status) {
    if (!Recognition || !window.isSecureContext) {
      button.disabled = true;
      status.textContent = "Voice input is unavailable in this browser context.";
      return;
    }

    const recognition = new Recognition();
    recognition.lang = navigator.language || "en-US";
    recognition.interimResults = false;
    recognition.continuous = false;
    let active = false;

    recognition.onstart = () => {
      active = true;
      button.textContent = "Stop voice input";
      status.textContent = "Listening; speech is handled by your browser.";
    };
    recognition.onresult = (event) => {
      const transcript = Array.from(event.results)
        .map((result) => result[0]?.transcript || "")
        .join(" ")
        .trim();
      if (!transcript) return;
      const start = input.selectionStart ?? input.value.length;
      const end = input.selectionEnd ?? start;
      input.setRangeText(`${input.value.slice(0, start) ? " " : ""}${transcript}`, start, end, "end");
      input.dispatchEvent(new Event("input", { bubbles: true }));
      status.textContent = "Voice transcription added to the message.";
    };
    recognition.onerror = (event) => {
      if (event.error === "not-allowed") {
        status.textContent = "Microphone access was denied.";
      } else if (event.error === "network") {
        status.textContent = "The browser speech service could not connect. Check your connection or try Chrome or Edge.";
      } else {
        status.textContent = `Voice input failed: ${event.error}.`;
      }
    };
    recognition.onend = () => {
      active = false;
      button.textContent = "Start voice input";
    };

    button.addEventListener("click", () => {
      if (active) {
        recognition.stop();
        return;
      }
      status.textContent = "Requesting microphone access.";
      try {
        recognition.start();
      } catch (error) {
        status.textContent = `Voice input could not start: ${error.message}`;
      }
    });
  }

  function attachLocalRecognition(button, input, status) {
    const AudioContext = window.AudioContext || window.webkitAudioContext;
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia || !AudioContext) {
      button.disabled = true;
      status.textContent = "Local voice input is unavailable in this browser.";
      return;
    }
    let phase = "idle";
    let stream = null;
    let context = null;
    let source = null;
    let processor = null;
    let mute = null;
    let timer = null;
    let controller = null;
    let generation = 0;
    let chunks = [];
    let sampleCount = 0;

    function setPhase(next) {
      phase = next;
      button.textContent = next === "idle" ? "Start local voice" :
        next === "processing" ? "Transcribing locally" : "Stop local voice";
      window.dispatchEvent(new CustomEvent("aether-local-voice-state", {
        detail: { active: next !== "idle", stoppable: next !== "processing" }
      }));
    }

    function release() {
      clearTimeout(timer);
      timer = null;
      if (processor) { processor.onaudioprocess = null; processor.disconnect(); }
      if (source) source.disconnect();
      if (mute) mute.disconnect();
      if (stream) stream.getTracks().forEach((track) => track.stop());
      if (context) void context.close().catch(() => {});
      stream = null;
      context = null;
      source = null;
      processor = null;
      mute = null;
      chunks = [];
      sampleCount = 0;
    }

    function cancel() {
      if (phase === "idle") return;
      generation += 1;
      if (controller) controller.abort();
      controller = null;
      release();
      setPhase("idle");
      status.textContent = "Local voice input cancelled.";
    }

    async function transcribe(current, samples, sampleRate) {
      try {
        if (!samples.length) throw new Error("No audio was recorded.");
        const bytes = new Uint8Array(samples.length * 2);
        const view = new DataView(bytes.buffer);
        for (let index = 0; index < samples.length; index += 1) {
          const sample = Math.max(-1, Math.min(1, samples[index]));
          view.setInt16(index * 2, sample < 0 ? sample * 32768 : sample * 32767, true);
        }
        let binary = "";
        for (let index = 0; index < bytes.length; index += 8192) {
          binary += String.fromCharCode(...bytes.subarray(index, index + 8192));
        }
        controller = new AbortController();
        const response = await fetch("/api/speech/transcribe", {
          method: "POST", credentials: "same-origin", signal: controller.signal,
          headers: { "Content-Type": "application/json", Accept: "application/json" },
          body: JSON.stringify({ pcm: btoa(binary), sample_rate: sampleRate })
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.detail || "Local transcription failed.");
        if (current !== generation) return;
        const transcript = typeof result.text === "string" ? result.text.trim() : "";
        if (!transcript) {
          status.textContent = "No speech was recognized. Try again.";
        } else {
          const start = input.selectionStart ?? input.value.length;
          const end = input.selectionEnd ?? start;
          input.setRangeText(`${input.value.slice(0, start) ? " " : ""}${transcript}`, start, end, "end");
          input.dispatchEvent(new Event("input", { bubbles: true }));
          status.textContent = "Local transcript added. Review it before sending.";
        }
      } catch (error) {
        if (current === generation) status.textContent = `Local voice input failed: ${error.message}`;
      } finally {
        if (current === generation) { controller = null; release(); setPhase("idle"); }
      }
    }

    function finish() {
      if (phase !== "recording" || !context) return;
      const current = generation;
      const rate = context.sampleRate;
      const samples = new Float32Array(sampleCount);
      let offset = 0;
      for (const chunk of chunks) { samples.set(chunk, offset); offset += chunk.length; }
      setPhase("processing");
      release();
      status.textContent = "Transcribing on this computer.";
      void transcribe(current, samples, rate);
    }

    button.addEventListener("click", async () => {
      if (phase === "recording") { finish(); return; }
      if (phase === "requesting") { cancel(); return; }
      if (phase !== "idle") return;
      const current = ++generation;
      setPhase("requesting");
      status.textContent = "Requesting microphone access.";
      try {
        const acquired = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });
        if (current !== generation) { acquired.getTracks().forEach((track) => track.stop()); return; }
        stream = acquired;
        context = new AudioContext({ sampleRate: 16000 });
        if (context.sampleRate < 8000 || context.sampleRate > 48000 || !context.createScriptProcessor) {
          throw new Error("Local audio capture is unavailable in this browser.");
        }
        source = context.createMediaStreamSource(stream);
        processor = context.createScriptProcessor(2048, 1, 1);
        mute = context.createGain();
        mute.gain.value = 0;
        processor.onaudioprocess = (event) => {
          if (phase !== "recording") return;
          const inputSamples = event.inputBuffer.getChannelData(0);
          const remaining = context.sampleRate * 15 - sampleCount;
          const chunk = new Float32Array(inputSamples.subarray(0, remaining));
          chunks.push(chunk);
          sampleCount += chunk.length;
          if (sampleCount >= context.sampleRate * 15) finish();
        };
        source.connect(processor);
        processor.connect(mute);
        mute.connect(context.destination);
        await context.resume();
        if (current !== generation) return;
        setPhase("recording");
        status.textContent = "Listening locally. Press Stop when finished (15 seconds maximum).";
        timer = setTimeout(() => { if (current === generation) finish(); }, 15000);
      } catch (error) {
        if (current === generation) { release(); setPhase("idle"); status.textContent = `Microphone could not start: ${error.message}`; }
      }
    });
    window.addEventListener("aether-voice-stop", cancel);
    window.addEventListener("pagehide", cancel);
    setPhase("idle");
  }

  let speechGeneration = 0;
  let speechController = null;
  let playingAudio = null;
  let finishPlayback = null;

  function speak(text, rate = 0.9) {
    stopSpeaking();
    if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) return false;
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = rate;
    window.speechSynthesis.speak(utterance);
    return true;
  }

  async function speakLocal(text, rate = 0.9, status = () => {}, voice = "galileo") {
    stopSpeaking();
    const current = speechGeneration;
    const chunks = [];
    let remaining = text.trim();
    while (remaining.length > 2000) {
      let boundary = remaining.lastIndexOf(' ', 2000);
      if (boundary < 1000) boundary = 2000;
      chunks.push(remaining.slice(0, boundary));
      remaining = remaining.slice(boundary).trimStart();
    }
    if (remaining) chunks.push(remaining);
    if (!chunks.length) return;
    speechController = new AbortController();
    try {
      for (const chunk of chunks) {
        if (current !== speechGeneration) return;
        status('Preparing local voice.');
        const response = await fetch('/api/speech/synthesize', {
          method: 'POST', credentials: 'same-origin', signal: speechController.signal,
          headers: { 'Content-Type': 'application/json', Accept: 'audio/wav' },
          body: JSON.stringify({ text: chunk, rate, voice })
        });
        if (!response.ok) {
          let detail = 'Local neural voice is unavailable.';
          try { detail = (await response.json()).detail || detail; } catch (_) {}
          throw new Error(detail);
        }
        const blob = await response.blob();
        if (current !== speechGeneration) return;
        const url = URL.createObjectURL(blob);
        try {
          const audio = new Audio(url);
          playingAudio = audio;
          status('Reading with the local neural voice.');
          await new Promise((resolve, reject) => {
            finishPlayback = resolve;
            audio.onended = resolve;
            audio.onerror = () => reject(new Error('Audio playback failed.'));
            audio.play().catch(reject);
          });
        } finally {
          URL.revokeObjectURL(url);
          if (current === speechGeneration) { playingAudio = null; finishPlayback = null; }
        }
      }
      if (current === speechGeneration) status('Finished reading aloud.');
    } catch (error) {
      if (current === speechGeneration) throw error;
    } finally {
      if (current === speechGeneration) speechController = null;
    }
  }

  function stopSpeaking() {
    speechGeneration += 1;
    if (speechController) speechController.abort();
    speechController = null;
    if (playingAudio) { playingAudio.pause(); playingAudio = null; }
    if (finishPlayback) { finishPlayback(); finishPlayback = null; }
    if (window.speechSynthesis) window.speechSynthesis.cancel();
  }

  return { attachRecognition, attachLocalRecognition, speak, speakLocal, stopSpeaking };
})();
