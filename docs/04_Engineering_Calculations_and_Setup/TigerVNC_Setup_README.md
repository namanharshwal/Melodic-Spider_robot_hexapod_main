# Jetson VNC & Headless Display Architecture

This document describes the two distinct VNC and Display streams running in parallel on this Jetson (Spider Robot), how they work, and how they are configured to run stably.

---

## 1. Main TigerVNC Desktop (For Remote Development)

This is the traditional VNC server that provides a full XFCE4 graphical desktop environment for writing code, using terminals, and general file management.

*   **Display:** `:2`
*   **Target Port:** `5902` (Internally bound)
*   **External Port:** `5900` (Forwarded seamlessly to 5902 via iptables)
*   **Resolution:** 1280x800
*   **Systemd Service:** `vncserver@2.service`
*   **Window Manager:** `xfce4` (managed via `~/.vnc/xstartup`)

### How to Connect
Simply open your TigerVNC Viewer or RealVNC client and connect to:
```
10.206.67.72:5900 (or simply 10.206.67.72)
```
*Note: Due to X11 socket conflicts on the Jetson, the TigerVNC server is physically running on port `5902`. We use an `iptables` rule at boot (in `/etc/rc.local`) to permanently and transparently redirect any incoming traffic on `5900` into `5902`. This gives you the convenience of the default VNC port without the instability of binding to Display `:0`.*

### Useful Commands
*   **Check Status:** `sudo systemctl status vncserver@2.service`
*   **Restart Server:** `sudo systemctl restart vncserver@2.service`
*   **View Logs:** `cat ~/.vnc/jetson-desktop:2.log`

---

## 2. Headless RViz Web Stream (For the Web Dashboard)

This is a specialized, headless stream designed purely to run the `rviz` visualization tool. It runs without any desktop panels, taskbars, or backgrounds, so it perfectly fills the web dashboard window.

*   **Display:** `:99` (Virtual Xvfb Framebuffer)
*   **VNC Engine:** `x11vnc`
*   **Raw VNC Port:** `5905` (Bound only to localhost for security)
*   **Web WebSocket Port:** `6080` (Streamed to the browser via `websockify`)
*   **Systemd Service:** `spider_vnc.service`
*   **Window Manager:** `openbox` (Ultra-lightweight, no panels)

### How it Works
1. `spider_vnc.service` runs the script `~/start_rviz_vnc.sh`.
2. The script creates an invisible 1920x1080 display using `Xvfb :99`.
3. It boots `openbox` onto the display to allow window management (essential for RViz to render correctly).
4. `x11vnc` captures Display `:99` and streams it to localhost port `5905`. (It uses `-noipv6`, `-httpport 0`, and `-localhost` to strictly prevent it from leaking into port 5900 and crashing the TigerVNC server).
5. Finally, the backend dashboard script (`start_spider_dashboard.sh`) uses `websockify` to translate port `5905` into a WebSockets stream on port `6080`.
6. When `roslaunch` scripts are executed by the web server (e.g., SLAM or Navigation), they export `DISPLAY=:99` and pass the `--fullscreen` argument to RViz so it perfectly fills the invisible screen.

### Useful Commands
*   **Check Status:** `sudo systemctl status spider_vnc.service`
*   **Restart Stream:** `sudo systemctl restart spider_vnc.service`

---

## 3. Network Configuration (DHCP Mobile Hotspot)
The Jetson's Wi-Fi connection (`nammy-jetson` on `wlan0`) is permanently locked to a static IP address to ensure remote tools always connect seamlessly.

*   **Static IP:** `10.206.67.72`
*   **Gateway:** `10.206.67.147`
*   **DNS:** `10.206.67.147` (Primary), `8.8.8.8` (Secondary)

If you ever need to change Wi-Fi networks, you can re-enable DHCP (Dynamic IP) via the `nmcli` command line tool or via the NetworkManager applet in the TigerVNC desktop.
