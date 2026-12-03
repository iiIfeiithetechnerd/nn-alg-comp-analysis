import sys
import os
import numpy as np

V_ERR_SCALE = 20.0
DV_ERR_SCALE = 5.0
CURRENT_SCALE = 3.3

class NeuralNetwork:
    def __init__(self, input_size=3, hidden_size=8, output_size=1, learning_rate=0.05):
        self.W1 = np.random.randn(input_size, hidden_size) * 0.1
        self.b1 = np.zeros((1, hidden_size))
        self.W2 = np.random.randn(hidden_size, output_size) * 0.1
        self.b2 = np.zeros((1, output_size))
        self.learning_rate = learning_rate

    def relu(self, Z):
        return np.maximum(0, Z)

    def relu_derivative(self, Z):
        return (Z > 0).astype(float)

    def forward(self, X):
        self.X = np.atleast_2d(X)
        self.Z1 = np.dot(self.X, self.W1) + self.b1
        self.A1 = self.relu(self.Z1)
        self.Z2 = np.dot(self.A1, self.W2) + self.b2
        return self.Z2

    def backward(self, y):
        y = np.atleast_2d(y)
        m = y.shape[0]
        error_output = self.Z2 - y
        error_hidden = np.dot(error_output, self.W2.T) * self.relu_derivative(self.Z1)

        self.W2 -= (self.learning_rate / m) * np.dot(self.A1.T, error_output)
        self.b2 -= (self.learning_rate / m) * np.sum(error_output, axis=0, keepdims=True)
        self.W1 -= (self.learning_rate / m) * np.dot(self.X.T, error_hidden)
        self.b1 -= (self.learning_rate / m) * np.sum(error_hidden, axis=0, keepdims=True)

    def save(self, path="weights.npz"):
        np.savez(path, W1=self.W1, b1=self.b1, W2=self.W2, b2=self.b2)

    def load(self, path="weights.npz"):
        data = np.load(path)
        self.W1, self.b1, self.W2, self.b2 = data['W1'], data['b1'], data['W2'], data['b2']

def normalize_inputs(v_error, delta_v_error, d_t):
    return np.column_stack([
        v_error / V_ERR_SCALE,
        delta_v_error / DV_ERR_SCALE,
        d_t / CURRENT_SCALE
    ])

def pretrain_offline():
    """This generates artificial turbine state vectors to pre-train weights before trials"""
    nn = NeuralNetwork(learning_rate=0.05)
    np.random.seed(42)

    raw_v_err = np.random.uniform(-20.0, 20.0, size=(2000, 1))
    raw_dv_err = np.random.uniform(-5.0, 5.0, size=(2000, 1))
    raw_current = np.random.uniform(0.0, 3.3, size=(2000, 1))

    # Normalize the nputs to use the same scale as run_control_loop()
    X_train = normalize_inputs(raw_v_err, raw_dv_err, raw_current)

    # Includes the non-linear load
    current_comp = -0.015 * ((raw_current / CURRENT_SCALE) ** 2)
    y_train = -(0.005 * raw_v_err + 0.002 * raw_dv_err) + current_comp

    for _ in range(1000):
        nn.forward(X_train)
        nn.backward(y_train)

    nn.save("weights.npz")
    print("Saved pre-trained weights to weights.npz")

def run_control_loop():
    if not os.path.exists("weights.npz"):
        sys.stderr.write("Error: weights.npz was not found. Try to run python3 neural_net.py --train.")
        sys.exit(1)

    nn = NeuralNetwork()
    nn.load("weights.npz")

    v_target = 50.0
    prev_error = 0.0
    duty_cycle = 0.5

    for line in sys.stdin:
        parts = line.strip().split(",")
        if len(parts) >= 3:
            try:
                v_actual = float(parts[1])
                d_t = float(parts[2])

                # Input vector x1 = [V_error(t), delta_V_error(t), d(t)]
                v_error = v_target - v_actual
                delta_v_error = v_error - prev_error
                prev_error = v_error

                # Normalize inputs roughly to [-1, 1] range for neural net stability
                x_vec = np.array([[v_error / 20.0, delta_v_error / 5.0, d_t / 3.3]])
                
                # Forward pass -> y1 -> D(t) = D(t-1) + y1
                y1 = float(nn.forward(x_vec)[0, 0])
                duty_cycle = max(0.0, min(1.0, duty_cycle + y1))

                sys.stdout.write(f"{duty_cycle:.4f}\n")
                sys.stdout.flush()
            except ValueError:
                pass

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--train":
        pretrain_offline()
    else:
        run_control_loop()