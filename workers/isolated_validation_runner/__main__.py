import os

import uvicorn


def main() -> None:
    environment = os.environ.get("AETHER_VALIDATION_RUNNER_ENVIRONMENT", "").strip().lower()
    certificate = os.environ.get("AETHER_VALIDATION_RUNNER_CERT", "").strip()
    private_key = os.environ.get("AETHER_VALIDATION_RUNNER_KEY", "").strip()
    if bool(certificate) != bool(private_key):
        raise RuntimeError("Both runner TLS certificate and key are required.")
    local_http_allowed = (
        environment in {"local", "development", "cloudflare-tunnel"}
        and os.environ.get("AETHER_VALIDATION_RUNNER_ALLOW_HTTP") == "true"
    )
    if not certificate and not local_http_allowed:
        raise RuntimeError("Runner TLS is required unless local HTTP development is explicitly enabled.")
    host = "127.0.0.1" if environment == "cloudflare-tunnel" else "0.0.0.0"

    uvicorn.run(
        "runner.app:app",
        host=host,
        port=8090,
        ssl_certfile=certificate or None,
        ssl_keyfile=private_key or None,
    )


if __name__ == "__main__":
    main()