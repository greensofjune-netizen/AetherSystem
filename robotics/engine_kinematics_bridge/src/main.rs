use serde::{Deserialize, Serialize};

mod gcode;
mod quad_lang;

#[derive(Clone, Debug, Deserialize, PartialEq, Serialize)]
struct KinematicFrame {
    x: f64,
    y: f64,
    z: f64,
    rx: f64,
    ry: f64,
    rz: f64,
    velocity_mm_s: f64,
}

impl KinematicFrame {
    fn validate(&self) -> Result<(), String> {
        let values = [
            self.x,
            self.y,
            self.z,
            self.rx,
            self.ry,
            self.rz,
            self.velocity_mm_s,
        ];
        if values.iter().any(|value| !value.is_finite()) {
            return Err("frame values must be finite".to_string());
        }
        if self.velocity_mm_s < 0.0 {
            return Err("velocity_mm_s must be non-negative".to_string());
        }
        Ok(())
    }

    fn encoded(&self) -> Result<String, String> {
        self.validate()?;
        Ok(format!(
            "[{:.3},{:.3},{:.3},{:.3},{:.3},{:.3},{:.1}]",
            self.x,
            self.y,
            self.z,
            self.rx,
            self.ry,
            self.rz,
            self.velocity_mm_s
        ))
    }

    #[allow(dead_code)]
    fn gcode(&self, include_rotary: bool) -> Result<String, String> {
        gcode::frame_to_gcode(
            &gcode::CKinematicFrame {
                x: self.x,
                y: self.y,
                z: self.z,
                rx: self.rx,
                ry: self.ry,
                rz: self.rz,
                velocity_mm_s: self.velocity_mm_s,
            },
            include_rotary,
        )
    }
}

fn encode_frame(frame: &KinematicFrame) -> Result<String, String> {
    frame.encoded()
}

fn main() {
    let input = std::env::args()
        .nth(1)
        .unwrap_or_else(|| {
            r#"{"x":450.0,"y":-120.5,"z":300.0,"rx":180.0,"ry":0.0,"rz":90.0,"velocity_mm_s":250.0}"#
                .to_string()
        });

    let frame: KinematicFrame = match serde_json::from_str(&input) {
        Ok(frame) => frame,
        Err(error) => {
            eprintln!("invalid frame: {error}");
            std::process::exit(2);
        }
    };

    match encode_frame(&frame) {
        Ok(payload) => {
            println!("{payload}");
            eprintln!(
                "Live serial streaming is {}.",
                gcode::serial_streaming_status()
            );
        }
        Err(error) => {
            eprintln!("invalid frame: {error}");
            std::process::exit(2);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn serializes_the_reference_frame() {
        let frame = KinematicFrame {
            x: 450.0,
            y: -120.5,
            z: 300.0,
            rx: 180.0,
            ry: 0.0,
            rz: 90.0,
            velocity_mm_s: 250.0,
        };

        assert_eq!(
            encode_frame(&frame).unwrap(),
            "[450.000,-120.500,300.000,180.000,0.000,90.000,250.0]"
        );
    }

    #[test]
    fn rejects_non_finite_and_negative_velocity_values() {
        let mut frame = KinematicFrame {
            x: 0.0,
            y: 0.0,
            z: 0.0,
            rx: 0.0,
            ry: 0.0,
            rz: 0.0,
            velocity_mm_s: 0.0,
        };

        frame.velocity_mm_s = -1.0;
        assert!(encode_frame(&frame).is_err());

        frame.velocity_mm_s = f64::NAN;
        assert!(encode_frame(&frame).is_err());
    }
}
