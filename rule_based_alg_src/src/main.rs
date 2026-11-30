use std::io::{self, BufRead, Write};

fn main() {
    let v_target: f64 = 50.0 // Target turbine voltage
    let kp: f64 = 0.005; // Proportional gain
    let kd: f64 = 0.002; // Derivative gain

    let mut prev_error: f64 = 0.0; 
    let mut duty_cycle: f64 = 0.5;

    let stdin = io::stdin();
    let mut stdout = io::stdout();

    for line in stdin.lock().lines() {
        if let Ok(text) = line {
            let parts: Vec<&str> = text.trim().split(',').collect();
            if parts.len() == 3 {
                if let Ok(v_actual) = parts[1].parse::<f64>() {
                    let v_error = v_target - v_actual;
                    let delta_v_error = v_error - prev_error;
                    prev_error = v_error;

                    let y1 = -(kp * (v_error + kd) * delta_v_error);

                    duty_cycle = (duty_cycle + y1).clamp(0.0, 1.0);

                    writeln!(stdout, "{:.4}", duty_cycle).unwrap();
                    stdout.flush().unwrap();
                }
            }
        }
    }
}