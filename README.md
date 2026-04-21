# Gaucho-Cal

A full-stack, AI-powered Calorie Counter and Neural Voice Diagnostics system. Features real-time offline transcription, mathematical metabolic forecasting (TDEE/Mifflin-St Jeor), and a sci-fi inspired unified dashboard interface.

## 🚀 Easy Installation (Windows)

We provide an automated setup script that drastically simplifies installing `npm` and `pip` packages.

**Prerequisites:** 
You must have [Python 3.9+](https://www.python.org/downloads/) and [Node.js](https://nodejs.org/) installed on your machine.

1. Double click or run **`install.ps1`** inside powershell. 
   > This script will automatically download the required python and react dependencies.
2. Double click **`start_gaucho.bat`** to boot up the application!
   > **Note:** A fresh `gaucho_cal.db` SQLite database will be automatically created on your computer the first time you boot the servers.

## 🌐 Network Configuration & Microphone Access

By default, the `start_gaucho.bat` file runs the API and frontend on hardcoded IP endpoints (e.g. `10.0.0.117`) rather than `localhost`.

If you are accessing the voice/microphone feature across a local network rather than strictly `localhost` you will need to bypass your browser's SSL strict restrictions for your custom IP!

**To enable the Microphone Neural Uplink securely:**
1. Open your Chromium-based browser (Chrome, Edge, Brave).
2. Go to `chrome://flags/#unsafely-treat-insecure-origin-as-secure`
3. Enter the exact IP address the frontend is running on (e.g., `http://10.0.0.117:5173`)
4. Set the flag to **Enabled** and Relaunch your browser!

This unlocks offline local network voice commands securely without needing a formal CA cert!

---
*Developed under the Gaucho Trajectory engine protocols.*
