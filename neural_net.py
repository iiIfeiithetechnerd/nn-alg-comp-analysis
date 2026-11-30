import sys
import os
import numpy as np

class neural_network:
    def __init__(self, input_size=3, hidden_size=8, output_size=1, learning_rate=0.1):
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