# De’Longhi Eletta Ultra for Home Assistant

Check whether your coffee machine is ready, turn it on from standby, or send it back to standby. This unofficial integration uses your existing **My Coffee Lounge** account. It also exposes the alarms, maintenance information and drink counters your machine reports.

**Tested on one EU Eletta Ultra ECAM47080 showing firmware 1.3.1 in Home Assistant.** Both power buttons were tested on a real machine with version 0.2.0. The machine confirmed both transitions. The switch uses the same command path. Other models, firmware versions and account regions have not been verified.

## Before installing

- Use Home Assistant 2024.11 or newer. This is the declared minimum. Only one installation has been tested.
- Pair your machine in My Coffee Lounge first. Confirm that the owner account can control it over mobile data. Keep the machine connected to Wi-Fi and mains power.
- Power control requires an **EU owner account**, **ECAM47080**, cloud telemetry and internet access. Shared machines may appear in discovery but cannot receive power requests from this integration.
- For machines using the older **Coffee Link** app, see [delonghi-ha](https://github.com/sk7n4k3d/delonghi-ha).
- Back up Home Assistant before installation. If the original Daedalus integration already manages this machine, disable that entry to avoid duplicate connections.

## Install

### HACS or Marketplace

1. In HACS, open **⋮ → Custom repositories**. In the built-in Marketplace, use **Add from link**.
2. Enter the repository URL below and choose **Integration** if prompted.

   `https://github.com/mihacretu/eletta-ultra-ha`

3. Find **De'Longhi My Coffee Lounge · Eletta Ultra**, download the latest release and restart Home Assistant. A restart interrupts running scripts and automations.

### Manual installation

Download the source ZIP from [Releases](https://github.com/mihacretu/eletta-ultra-ha/releases/latest). Copy only the extracted `custom_components/eletta_ultra` directory into your Home Assistant configuration directory under `custom_components`. Confirm that `/config/custom_components/eletta_ultra/manifest.json` exists and restart Home Assistant.

## Connect your machine

1. Open **Settings → Devices & services → Add integration**. Search for **Eletta Ultra**.
2. Sign in with your My Coffee Lounge email and password. Select the account region that contains your machine. Choose **EU** for the tested configuration.
3. Enable **cloud telemetry** and select your machine. If already configured, open the integration and select **Configure** to enable telemetry.
4. Choose cloud-only monitoring if offered, or enter the machine’s local IP address. Verify its certificate fingerprint on your trusted network before accepting it. Remote power commands use the cloud even with a LAN connection.
5. Open the device page. Wait for **Coffee machine state** to report a known value before testing.

## First power test

Stay next to the machine. Startup and shutdown can dispense hot rinse water. Check the water tank and drip tray, keep the spouts clear, and keep hands away. Avoid unattended startup schedules.

| Control | Required state | Expected result |
| --- | --- | --- |
| **Turn on** | Standby | Initialization, then Idle |
| **Turn off** | Idle | Standby |
| **Power** | Standby or Idle | Uses the same checks as the buttons |
| **Coffee machine state** | Any | Last reported state, including Busy during operation |

Press once and wait for confirmation. Allow **at least 60 seconds between requests**. The switch displays the reported state and may lag while the machine warms up. The integration checks ownership, model, firmware information and current state before sending a request. It checks for a matching acknowledgement and a newer status report. It never retries a power request automatically. Turning off puts the machine in standby. Brewing is outside the scope of this release.

## Dashboard and optional Android alerts

Open the device page and use **Add to dashboard** for the Power switch and Coffee machine state sensor. Choose entities from your own device because entity IDs vary by installation.

For notifications, open **Settings → Automations & scenes → Blueprints → Import blueprint** and paste the [Android status blueprint URL](https://github.com/mihacretu/eletta-ultra-ha/blob/main/blueprints/automation/eletta/stare.yaml). Select the **Coffee machine state** sensor and a phone running Home Assistant Companion. Tap a notification to open My Coffee Lounge. Short transitions may be missed between cloud polls.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Empty device list | Verify the sign-in method and account region in My Coffee Lounge. An account can show different device lists in EU and US. Check these before pairing again. |
| No power controls | Check the EU region, cloud telemetry and disabled entities. Restart after updating. |
| Unknown or unavailable state | Check Wi-Fi, internet and account authentication. Allow a full polling cycle of about two minutes. |
| Request blocked | Wait for Idle or Standby and the one-minute cooldown. Commands are blocked during initialization and brewing. |
| Unconfirmed request | Check the machine in person. Do not retry automatically. If needed, use My Coffee Lounge to change its state. A newer report showing a different state is required to clear an uncertain request. |
| Old learning buttons | Version 0.2.1 removes obsolete registry entries during setup. Remove any dashboard cards or automations that still refer to those buttons. Existing active entity IDs and custom names are preserved. |

## Upgrades and privacy

Update through the same installation method, then restart Home Assistant. For manual upgrades, replace the integration directory with a clean copy. Reimport the optional blueprint to pick up updated notification text. The user interface and messages shipped by this project are in English. Machine-provided data and Home Assistant system messages may use other languages.

Home Assistant stores account and session information locally. Protect configuration files and backups. Never post credentials, tokens, serial numbers or unredacted diagnostics. [Report an issue](https://github.com/mihacretu/eletta-ultra-ha/issues) with your Home Assistant version, integration version, model, firmware, region, last state and sanitized error message.

## Development and credits

Run `python3 test_offline.py` from the repository root for simulated power transitions and registry cleanup tests. These tests do not connect to a real machine.

Based on [sk7n4k3d/delonghi-daedalus-ha](https://github.com/sk7n4k3d/delonghi-daedalus-ha) and the [FA9US warm-up protocol reference](https://github.com/FA9US/mycoffeeHASS). Distributed under the [MIT license](LICENSE). This community project is independent of De’Longhi.
