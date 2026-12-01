#[derive(Clone, Copy, Debug)]
pub struct CKinematicFrame {
    pub x: f64,
    pub y: f64,
    pub z: f64,
    pub rx: f64,
    pub ry: f64,
    pub rz: f64,
    pub velocity_mm_s: f64,
}

impl CKinematicFrame {
    pub fn validate(&self) -> Result<(), String> {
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
}

pub fn frame_to_gcode(
    frame: &CKinematicFrame,
    include_rotary: bool,
) -> Result<String, String> {
    frame.validate()?;
    let feedrate_mm_min = frame.velocity_mm_s * 60.0;
    if include_rotary {
        Ok(format!(
            "G1 X{:.3} Y{:.3} Z{:.3} A{:.3} B{:.3} C{:.3} F{:.1}\n",
            frame.x,
            frame.y,
            frame.z,
            frame.rx,
            frame.ry,
            frame.rz,
            feedrate_mm_min
        ))
    } else {
        Ok(format!(
            "G1 X{:.3} Y{:.3} Z{:.3} F{:.1}\n",
            frame.x, frame.y, frame.z, feedrate_mm_min
        ))
    }
}

pub fn serial_streaming_status() -> &'static str {
    "BLOCKED_NO_LIVE_SERIAL_OR_MOTION"
}

#[cfg(test)]
mod tests {
    use super::*;

    fn frame() -> CKinematicFrame {
        CKinematicFrame {
            x: 100.0,
            y: 50.0,
            z: -2.5,
            rx: 10.0,
            ry: 20.0,
            rz: 30.0,
            velocity_mm_s: 40.0,
        }
    }

    #[test]
    fn formats_linear_and_rotary_moves() {
        assert_eq!(
            frame_to_gcode(&frame(), false).unwrap(),
            "G1 X100.000 Y50.000 Z-2.500 F2400.0\n"
        );
        assert_eq!(
            frame_to_gcode(&frame(), true).unwrap(),
            "G1 X100.000 Y50.000 Z-2.500 A10.000 B20.000 C30.000 F2400.0\n"
        );
    }

    #[test]
    fn blocks_non_finite_values_and_live_serial() {
        let mut value = frame();
        value.x = f64::NAN;
        assert!(frame_to_gcode(&value, false).is_err());
        assert_eq!(serial_streaming_status(), "BLOCKED_NO_LIVE_SERIAL_OR_MOTION");
    }
}
