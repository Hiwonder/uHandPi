# uHandPi

English | [中文](README_cn.md)

## Product Overview

### About uHandPi

Have you ever imagined a robotic hand that could not only mimic your gestures in real time, but also understand the world around it through AI vision? For bionic hand platforms, bridging the gap between mechanical dexterity and genuine perceptual intelligence has long been an elusive goal.

The Hiwonder uHandPi is our answer to that challenge. Powered by a Raspberry Pi at its core and driven by high-performance PWM servos, uHandPi is a fully open-source bionic hand platform that fuses AI vision with fluid mechanical movement. It doesn't just move fingers — it perceives, interprets, and reacts. By leveraging cutting-edge computer vision libraries like MediaPipe and OpenCV, uHandPi can recognize hand gestures, track faces, follow color targets, and even play rock-paper-scissors with you — all in real time.

Available in both **Left Hand** and **Right Hand** configurations, uHandPi is the ideal platform for researchers, educators, and makers who want to explore the frontier of embodied AI, human-robot interaction, and bionic robotics — without being locked into expensive, closed-source proprietary systems.

### The Core: A Hardware-Software System Built for Bionic Intelligence

uHandPi's architecture is carefully layered to deliver both mechanical precision and AI versatility.

**Five-Finger Bionic Structure**: Modeled after the human hand's anatomy, uHandPi features five independently controllable fingers driven by PWM servos. With a rich library of 25 pre-built action groups — from single-finger gestures (index, middle, ring, pinky) to combined poses (OK sign, rock, gun, heart) — the hand can reproduce a wide range of human gestures with natural fluidity.

**Raspberry Pi Brain**: The on-board Raspberry Pi handles all vision processing and AI inference locally. This means no cloud dependency, lower latency, and full programmability. Its GPIO interface directly connects to the servo controller board, creating a clean hardware-software pipeline from perception to action.

**Servo Controller Integration**: A dedicated ROS Robot Controller board manages the PWM servo actuation and provides additional I/O for buzzers, RGB LEDs, motors, and GPIO expansion — enabling richer, multi-modal robot behaviors beyond just finger movement.

**Dual Hand Support**: Whether you need a left hand or a right hand, uHandPi ships in both variants with identical software capabilities, making it suitable for bilateral manipulation research or symmetric demo setups.

### The Software Stack: An Open Ecosystem Built for Developers

uHandPi runs on a Linux-based Raspberry Pi OS environment with a Python-first software stack designed for rapid prototyping and deep customization.

**AI-Powered Vision Functions**: The core application suite includes six fully open-source AI vision modules:
- **Gesture Recognition**: Uses MediaPipe Hands to detect and classify human hand gestures in real time, triggering corresponding finger poses on the uHandPi.
- **Rock-Paper-Scissors**: An interactive game mode that reads the player's hand gesture via camera and responds with a competing pose — combining vision inference with servo actuation.
- **Color Tracking**: Detects and tracks a user-defined color target in the camera frame using HSV color space segmentation and PID-based servo control.
- **Color Classification**: Identifies objects by color and triggers contextual action group responses.
- **Face Detection**: Detects human faces in the video stream using MediaPipe Face Detection.
- **Face Tracking**: Tracks a detected face across the frame using PID control, keeping it centered in view via servo feedback.

**RPC + MJPG Server Architecture**: uHandPi's main process launches both a JSON-RPC server (for app-based command dispatch) and an MJPG streaming server (for real-time video feed), enabling seamless integration with the Hiwonder mobile app or any custom control interface.

**Action Group System**: All finger poses are stored as binary action group files (`.d6a`), covering 25 pre-defined states ranging from individual finger extensions to complex multi-finger combinations. These can be triggered programmatically or extended with custom poses.

**PID Control**: Color tracking and face tracking functions employ a PID controller for smooth, responsive servo motion — avoiding the jitter common in naive threshold-based approaches.

### Extensibility & Learning: Your Platform for Bionic Exploration

uHandPi is designed as a modular, extensible platform that grows with your ambitions.

**Hardware Expansion**: The controller board exposes GPIO, PWM, and motor driver interfaces, allowing integration of additional sensors (ultrasonic, touch, pressure) or actuators for advanced haptic and sensory applications.

**Board Demo Library**: A comprehensive set of low-level hardware demo scripts (`board_demo/`) is included, covering bus servo control, PWM servo speed tuning, buzzer control, RGB LED effects, motor driving, and GPIO operations — perfect for understanding the full hardware stack.

**Common SDK**: A modular Python SDK (`common_sdk/`) provides reusable components including PID controllers, camera abstraction, action group controller, AprilTag detection, YAML configuration management, and coordinate transform utilities.

**Camera Calibration SDK**: A dedicated calibration toolkit (`camera_calibration_sdk/`) enables precise lens distortion correction and camera matrix estimation, ensuring accurate spatial reasoning for vision-based applications.

**Comprehensive Tutorials**: Structured learning materials guide you from basic hardware control to advanced AI vision applications, covering servo programming, computer vision pipelines, MediaPipe integration, and interactive game development.

## Official Resources

### Official Hiwonder

- **Official Website**: [https://www.hiwonder.com/](https://www.hiwonder.com/)
- **Product Page**: [https://www.hiwonder.com/products/uhandpi](https://www.hiwonder.com/products/uhandpi)
- **Official Documentation**: [https://docs.hiwonder.com/projects/uHandPi/en/latest/](https://docs.hiwonder.com/projects/uHandPi/en/latest/)
- **Technical Support**: support@hiwonder.com

## Getting Started

### Installation

Refer to the [official documentation](https://docs.hiwonder.com/projects/uHandPi/en/latest/) for detailed installation instructions specific to your hardware platform.

## Community & Support

- **GitHub Issues**: Report bugs and request features
- **Email Support**: support@hiwonder.com
- **Documentation**: Comprehensive guides and tutorials

## License

This project is open-source and available for educational and research purposes.

---

**Hiwonder** - Empowering Innovation in Robotics Education
