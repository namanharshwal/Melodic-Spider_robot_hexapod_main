# Robot Wi-Fi Hotspot Setup Guide (Jetson/Raspberry Pi)

This guide explains how to completely decouple a robot (like the Jetson or Raspberry Pi) from external Wi-Fi networks and mobile hotspots. By configuring the robot to act as its **own Access Point (AP)**, you establish a permanent, guaranteed static IP for VNC and web dashboards.

## Why Do We Need This?
Mobile hotspots (Android/iOS) dynamically randomize their subnet IP addresses (e.g., `192.168.43.x` today, `10.97.114.x` tomorrow). If you hardcode a static IP inside the robot to match a mobile hotspot, the robot will fail to connect the next time the phone randomizes its subnet.
By making the robot the router, its IP is permanently fixed (usually `10.42.0.1`), and your laptop/phone simply connect to it as clients.

---

## 1. Creating the Access Point via NetworkManager

The easiest and most robust way to set this up on modern Ubuntu/Linux systems is using `nmcli` (NetworkManager's command line interface), as it handles the DHCP server (`dnsmasq`) automatically.

Run the following commands in the terminal of the robot:

```bash
# 1. Create a new Wi-Fi connection named "Robot_Hotspot"
sudo nmcli con add type wifi ifname wlan0 con-name "Robot_Hotspot" autoconnect yes ssid "Spider_Robot_WiFi"

# 2. Configure it as an Access Point (AP), set the password, and share the connection
sudo nmcli con mod "Robot_Hotspot" 802-11-wireless.mode ap 802-11-wireless.band bg \
    ipv4.method shared \
    wifi-sec.key-mgmt wpa-psk \
    wifi-sec.psk "spider1234" \
    ipv4.addresses 10.42.0.1/24

# 3. Bring the hotspot online
sudo nmcli con up "Robot_Hotspot"
```

## 2. Testing the Connection

1. On your laptop or mobile phone, open your Wi-Fi settings.
2. Connect to the network **`Spider_Robot_WiFi`**.
3. Enter the password: **`spider1234`**.
4. Once connected, open your TigerVNC Client and connect directly to the robot's permanent IP: **`10.42.0.1`**.

## 3. Reverting back to standard Wi-Fi

If you ever need the robot to connect back to your home Wi-Fi to download packages from the internet:

```bash
# Turn off the hotspot
sudo nmcli con down "Robot_Hotspot"

# Connect back to a standard Wi-Fi network
sudo nmcli dev wifi connect "YOUR_HOME_WIFI_NAME" password "YOUR_WIFI_PASSWORD"
```

To turn the hotspot back on when leaving the house:
```bash
sudo nmcli con up "Robot_Hotspot"
```

---

## Technical Notes
- **`ipv4.method shared`**: This is the magic argument in NetworkManager. It automatically provisions the IP address `10.42.0.1` to the `wlan0` interface, spins up a hidden instance of `dnsmasq`, and automatically hands out IP addresses (like `10.42.0.50`) to any laptop or phone that connects to it.
- **Port Conflicts (VNC)**: If you use TigerVNC alongside a headless stream, ensure they are on different display ports (e.g., `:2` for desktop, `:99` for headless web streams). You can use `iptables` to redirect ports cleanly:
  `sudo iptables -t nat -A PREROUTING -p tcp --dport 5900 -j REDIRECT --to-port 5902`
