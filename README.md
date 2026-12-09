# Rule-Based Algorithm in Rust VS Neural Network in Python
## Introduction
This is a program that is meant to be used in science fair projects that does a competitive analysis between a rule-based algorithm and a neural network based controller. The goal is to see which one is more accurate by testing to see which one has the most error, as well as how they can be applied in most cases.

## Installation
Make sure your raspberry pi meets the following system requirements:
- Has at least 512MB of RAM
- Has an active Wi-fi connection (for cloning the repository , installing packages and compilers)

After verifying this, go ahead and clone the repository.

## Running the program
Run the following script in order to train the neural network:

```
python3 neural_net.py --train
```

In order to start a trial, also run the following scripts:

- In order to run a rule-based trial on the Pi 4, use the following script below:
  ```
  make rule PI=pi4 TRIAL=1 
  ```
- In order to run a neural network trial on the Pi 4, use the following script below:
  ```
  make nn PI=pi4 TRIAL=1 
  ```
- In order to run a rule-based trial on the Pi Zero, use the following script below:
  ```
  make rule PI=pi0 TRIAL=1 
  ```
- In order to run a neural network trial on the Pi Zero, use the following script below:
  ```
  make nn PI=pi0 TRIAL=2
  ```
pico_sdk_import.cmake source: https://github.com/raspberrypi/pico-sdk/blob/master/external/pico_sdk_import.cmake