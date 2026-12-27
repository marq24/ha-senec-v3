# <sub><img src="https://github.com/marq24/ha-senec-v3/raw/refs/heads/main/custom_components/senec/brand/icon48.png" style="align:bottom;"></sub> Home Assistant Integration for SENEC.Home V2.x/V3/V4|P4|E4 Systems
<!--
> [!NOTE]  
> Highlights information that users should take into account, even when skimming.

> [!TIP]
> Optional information to help a user be more successful.

> [!IMPORTANT]  
> Crucial information necessary for users to succeed.

> [!WARNING]  
> Critical content demanding immediate user attention due to potential risks.

> [!CAUTION]
> Negative potential consequences of an action.
-->

This Home Assistant Integration is providing information from SENEC.Home V2.x, SENEC.Home V3 and SENEC.Home V4|P4|E4 Systems. In addition and where possible, functions are provided to control the system.

__Please note__, _that this integration is not official and not supported by the SENEC development team. I am not affiliated with SENEC in any way._

> [!WARNING]
> ## General Disclaimer
> Please be aware that we are developing this integration to the best of our knowledge and belief, but can't give a guarantee. Therefore, use this integration **at your own risk**.

[![hacs_badge][hacsbadge]][hacs] [![hainstall][hainstallbadge]][hainstall] [![github][ghsbadge]][ghs] [![Wero][werobadge]][wero] [![Revolut][revolutbadge]][revolut] [![ApplePay][applepaybadge]][applepay] [![BuyMeCoffee][buymecoffeebadge]][buymecoffee] [![wise][wisebadge]][wise] [![PayPal][paypalbadge]][paypal] 

> [!WARNING]
> ## Disclaimer for WebAPI Based Integration
> ### SENEC WebAPI can break at any time — and there might be no fix!
> SENEC does not provide any kind of public-accessible API and/or documentation. The WebAPI can break at any time without notice. This means that the integration might stop working at any time, and there might be no fix available. Please be aware of this before using the WebAPI-based integration.
>  
> You __should <ins>not</ins> make yourself <ins>dependent</ins> on the WebAPI based integration__, as it might not work in the future. If you want to use the WebAPI based integration, please be aware that __you are using it at your own risk__.
> 
<!--
> I must admit that <ins>__I am not sure__</ins> if the WebAPI-Integration version <ins>__is available in the future__</ins>. it might be just coincident, but the latest changes in the infrastructure by SENEC __might indicate__ that SENEC is __actively working on blocking custom implementations__.
-->

## Setup / Installation

### Step I: Install the integration

#### Option 1: via HACS

- Install [Home Assistant Community Store (HACS)](https://hacs.xyz/)
- Add the integration repository (search for "SENEC.Home" in "Explore & Download Repositories")
- Use the 3-dots at the right of the list entry (not at the top bar!) to download/install the custom integration — the latest release version is automatically selected. Only select a different version if you have specific reasons.
- After you press download and the process has completed, you must __Restart Home Assistant__ to install all dependencies
- Setup the custom integration as described below (see _Step II: Adding or enabling the integration_)

__If you only find__ the `Senec solar system sensor` integration (which will not work any longer!) - please add this repo as custom repository https://github.com/marq24/ha-senec-v3 to HACS

#### Option 2: manual steps

- Copy all files from `custom_components/senec/` to `custom_components/senec/` inside your config Home Assistant directory.
- Restart Home Assistant to install all dependencies
 
### Step II: Adding or enabling the integration

__You must have installed the integration (manually or via HACS before)!__

#### Option 1: My Home Assistant (2021.3+)

Just click the following Button to start the configuration automatically (for the rest see _Option 2: Manually steps by step_):

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=senec)

#### Option 2: Manually step by step

Use the following steps for a manual configuration by adding the custom integration using the web interface and follow instruction on screen:

- Go to `Configuration -> Integrations` and add "SENEC.Home" integration
- Select the Integration Type (basically LAN or WebApi)
- LAN: (`SENEC.Home V3 hybrid/SENEC.Home V3 hybrid duo` or `SENEC.Home V2.1 or older`
  or `Internal inverter build into SENEC.Home V3 hybrid/hybrid duo`)
    - Provide display name for the device and its address (hostname or IP)
    - Provide the update interval
    - Provide the area where the battery is located
- WebAPI (`WEB.API: mein-senec.de Portal (usable with all SENEC.Home variants)`
  or `SENEC.Home V4|P4|E4/SENEC.Home V4|P4|E4 hybrid`):
    - Provide display name for the device
    - Provide your mein-senec.de login credentials
- SENEC.Connect (only for `SENEC.Home V4|P4|E4/SENEC.Home V4|P4|E4 hybrid`):
    - Provide display name for the device
    - Provide your primary or secondary SENEC.Connect key you have created before @ https://developer.senec.com/
    - Provide the update interval (should be greater the 60 seconds)

You can repeat this to add additional Integration entries (e.g. LAN + WebAPI)

<a id='inv-lnk'></a>


---
###### Advertisement / Werbung

### Switch to Tibber!

Are you still a customer of (IMHO totally overpriced) SENEC.Cloud as an electricity provider? Be smart switch to Tibber - that's what I did in october 2023.

If you want to join Tibber (become a customer), you might want to use my personal invitation link. When you use this link, Tibber will grant you and me a bonus of 50,-€ for each of us. This bonus then can be used in the Tibber store (not for your power bill) — e.g., to buy a Tibber Bridge. If you are already a Tibber customer and have not used an invitation link yet, you can also enter one afterward in the Tibber App (up to 14 days). [[see official Tibber support article](https://support.tibber.com/en/articles/4601431-tibber-referral-bonus#h_ae8df266c0)]

Please consider [using my personal Tibber invitation link to join Tibber today](https://invite.tibber.com/6o0kqvzf) or Enter the following code: 6o0kqvzf (six, oscar, zero, kilo, quebec, victor, zulu, foxtrot) afterward in the Tibber App - TIA!

---


## Switching to this fork

If you used previously the source of this fork created by [@mchwalisz](https://github.com/mchwalisz), please look at "[Switching [to this] Fork](https://github.com/marq24/ha-senec-v3/issues/14)", before using this integration.

## Contributing

Bug reports, technical findings and contributions are welcome.

Before opening a feature request or pull request, please read my [contribution guidelines](CONTRIBUTING.md).

### Want to report an issue?

Please use the [GitHub Issues](https://github.com/marq24/ha-senec-v3/issues) for reporting any issues you encounter with this integration. Please be so kind before creating a new issues, check the closed ones, if your problem have been already reported (& solved). Furthermore, I would kindly ask you to check:

#### 1. Consider providing DEBUG Log output
There is a short [tutorial/guide 'How to provide DEBUG log' here](docs/HA_DEBUG.md) - please take the time to quickly go through it. [open link from external (HACS)](https://github.com/marq24/ha-senec-v3/blob/main/docs/HA_DEBUG.md)

#### 2. In case of implausible data 
It will happen, that the data that is displayed by this integration does not make much sense (to you) - Of course this could be always the case, that something in this integration has been messed up - but so far - in all reported issues the root cause of implausible data was/is, that the SENEC.Home device itself already provided this data. So we have the SHIT-__IN__ - SHIT-__OUT__ principle here.

So when you have implausible data - please open in the case of the local polling integration  `https://[YOUR-SENEC-IP-HERE]//vars.html` (the two `/` before the `vars.html` are important) and check, if the values are already implausible there. For the WebAPI integration, check the SENEC-App or use `https://mein-senec.de`.


## Functional Overview

### Supported Devices

The following devices are currently supported:

| Device                                                                                                                                                                   | Description                                                                                                                                                                                                                                                                     |
|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| SENEC.IES\|G1\|G2 Systems (before 2016) like:<br/>SENEC.HOME&nbsp;4.0&nbsp;/&nbsp;Blei or SENEC.HOME&nbsp;5.0/7.5/10.0&nbsp;/&nbsp;Lithium or SENEC.HOME&nbsp;15.0&nbsp;/&nbsp;Lithium | You can use the features and sensors provided by your device via the local polling (recommended poll max. every 5 minutes via lala.cgi). _The support via the Web API (via mein-senec.de) is currently unknown_                                                                 | 
| SENEC.HOME&nbsp;V2.x                                                                                                                                                     | You can use the features and sensors provided by your device via the local polling (via lala.cgi) and the Web API (via mein-senec.de)                                                                                                                                           | 
| SENEC.HOME&nbsp;V3                                                                                                                                                       | You can use the features and sensors provided by your device via the local polling (via lala.cgi) and the Web API (via mein-senec.de)                                                                                                                                           | 
| SENEC.HOME&nbsp;V4\|P4\|E4                                                                                                                                               | Since the device does not provide local access via a build in webserver, you can just use the features and sensors provided via the Web API (via mein-senec.de) or via the SENEC.Connect API (currently 45000 request/month free).                                              | 
| SENEC.Inverter&nbsp;V3                                                                                                                                                   | [When you have connected the internal inverter(s) with your LAN](#build-in-inverters), you will be able to access information via the Local API. Please see: "Connecting the internal (build in) SENEC Inverter Hardware to your LAN and use it in HA" for further information. | 

### Local Polling

The following features and sensors are provided by polling the build in webserver of your SENEC device: Since this is a long list, not everything is enabled by default.

To enable a disabled function or sensor navigate to Settings -> Devices and Services, select the integration and click "configuration" of the device. In the list you can see the status and have also the option to enable/disable them.

#### Features

The following features are provided by the local polling:

| Feature              | Description                                                                                                                                                                                                                                                                                                                                                                                   | enabled by default |
|----------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------|
| Load Battery         | With this switch you can load the battery manually                                                                                                                                                                                                                                                                                                                                            | yes                |
| Lithium Storage Mode | EXPERIMENTAL: Switch to enable 'storage mode' [state: LITHIUM SAFE MODE DONE'] [disabled by default]. The functionality of this switch is currently __not known__ - IMHO this will disable the functionality of the PV! __Please Note, that once enabled and then disable again the system will go into the 'INSULATION TEST' mode__ for a short while (before returning to normal operation) | no                 |
| Wallbox I-IV Control | Requires the additionally the WebAPI to be installed - [please see the separate section for details](#wb-control)                                                                                                                                                                                                                                                                             | no                 |

#### Sensors

The following Sensors are provided by the local polling:

<!-- You can find the [complete list with additional details in the SENSORS_DETAILS.md](docs/SENSORS_DETAILS.md) -->

| Sensor                                       | default entity name                                                                                   | enabled by default | remark                                                                                      |
|----------------------------------------------|-------------------------------------------------------------------------------------------------------|--------------------|---------------------------------------------------------------------------------------------|
| System State (translated to DE & IT)         | sensor.senec_system_state                                                                             | yes                |                                                                                             |
| Battery Temperature                          | sensor.senec_battery_temp                                                                             | yes                |                                                                                             |
| Case Temperature                             | sensor.senec_case_temp                                                                                | yes                |                                                                                             |
| Controller Temperature                       | sensor.senec_mcu_temp                                                                                 | yes                |                                                                                             |
| Solar Generated Power                        | sensor.senec_solar_generated_power                                                                    | yes                |                                                                                             |
| House Power                                  | sensor.senec_house_power                                                                              | yes                |                                                                                             |
| Battery State Power                          | sensor.senec_battery_state_power                                                                      | yes                |                                                                                             |
| Battery Charge Power                         | sensor.senec_battery_charge_power                                                                     | yes                |                                                                                             |
| Battery Discharge Power                      | sensor.senec_battery_discharge_power                                                                  | yes                |                                                                                             |
| Battery Charge Percent                       | sensor.senec_battery_charge_percent                                                                   | yes                |                                                                                             |
| Grid State Power                             | sensor.senec_grid_state_power                                                                         | yes                |                                                                                             |
| Grid Imported Power                          | sensor.senec_grid_imported_power                                                                      | yes                |                                                                                             |
| Grid Exported Power                          | sensor.senec_grid_exported_power                                                                      | yes                |                                                                                             |
| MPP1-MMP3 Voltage/Potential                  | sensor.senec_solar_mpp1_potential - sensor.senec_solar_mpp3_potential                                 | yes                |                                                                                             |
| MPP1-MMP3 Current                            | sensor.senec_solar_mpp1_current - sensor.senec_solar_mpp3_current                                     | yes                |                                                                                             |
| MPP1-MMP3 Power                              | sensor.senec_solar_mpp1_power - sensor.senec_solar_mpp3_power                                         | yes                |                                                                                             |
| Enfluri Net Frequency                        | sensor.senec_enfluri_net_freq                                                                         | yes                |                                                                                             |
| Enfluri Net Total Power                      | sensor.senec_enfluri_net_power_total                                                                  | yes                |                                                                                             |
| Enfluri Net Voltage/Potential Phase 1-3      | sensor.senec_enfluri_net_potential_p1 - sensor.senec_enfluri_net_potential_p3                         | yes                |                                                                                             |
| Enfluri Net Current Phase 1-3                | sensor.senec_enfluri_net_current_p1 - sensor.senec_enfluri_net_current_p3                             | yes                |                                                                                             |
| Enfluri Net Power Phase 1-3                  | sensor.senec_enfluri_net_power_p1 - sensor.senec_enfluri_net_power_p3                                 | yes                |                                                                                             |
| Enfluri Usage Frequency                      | sensor.senec_enfluri_usage_freq                                                                       | no                 |                                                                                             |
| Enfluri Usage Total Power                    | sensor.senec_enfluri_usage_power_total                                                                | no                 |                                                                                             |
| Enfluri Usage Voltage/Potential Phase 1-3    | sensor.senec_enfluri_usage_potential_p1 - sensor.senec_enfluri_usage_potential_p3                     | no                 |                                                                                             |
| Enfluri Usage Current Phase 1-3              | sensor.senec_enfluri_usage_current_p1 - sensor.senec_enfluri_usage_current_p3                         | no                 |                                                                                             |
| Enfluri Usage Power Phase 1-3                | sensor.senec_enfluri_usage_power_p1 - sensor.senec_enfluri_usage_power_p3                             | no                 |                                                                                             |
| Load Battery                                 | switch.senec_safe_charge                                                                              | yes                |                                                                                             |
| Lithium Storage Mode - PV OFF                | switch.senec_li_storage_mode                                                                          | no                 | current functionality is unknown yet                                                        |
| Battery Module A: Cell Temperature A1-A6     | sensor.senec_bms_cell_temp_a1 - sensor.senec_bms_cell_temp_a6                                         | no                 |                                                                                             |
| Battery Module B: Cell Temperature B1-B6     | sensor.senec_bms_cell_temp_b1 - sensor.senec_bms_cell_temp_b6                                         | no                 |                                                                                             |
| Battery Module C: Cell Temperature C1-C6     | sensor.senec_bms_cell_temp_c1 - sensor.senec_bms_cell_temp_c6                                         | no                 |                                                                                             |
| Battery Module D: Cell Temperature D1-D6     | sensor.senec_bms_cell_temp_d1 - sensor.senec_bms_cell_temp_d6                                         | no                 |                                                                                             |
| Battery Module A: Cell Voltage A1-A14        | sensor.senec_bms_cell_volt_a1 - sensor.senec_bms_cell_volt_a14                                        | no                 |                                                                                             |
| Battery Module B: Cell Voltage B1-B14        | sensor.senec_bms_cell_volt_b1 - sensor.senec_bms_cell_volt_a14                                        | no                 |                                                                                             |
| Battery Module C: Cell Voltage C1-C14        | sensor.senec_bms_cell_volt_c1 - sensor.senec_bms_cell_volt_a14                                        | no                 |                                                                                             |
| Battery Module D: Cell Voltage D1-D14        | sensor.senec_bms_cell_volt_d1 - sensor.senec_bms_cell_volt_d14                                        | no                 |                                                                                             |
| Battery Module A-D: Voltage                  | sensor.senec_bms_voltage_a - sensor.senec_bms_voltage_d                                               | no                 |                                                                                             |
| Battery Module A-D: Current                  | sensor.senec_bms_current_a - sensor.senec_bms_current_d                                               | no                 |                                                                                             |
| Battery Module A-D: State of Charge          | sensor.senec_bms_soc_a - sensor.senec_bms_soc_d                                                       | no                 |                                                                                             |
| Battery Module A-D: State of Health          | sensor.senec_bms_soh_a - sensor.senec_bms_soh_d                                                       | no                 |                                                                                             |
| Battery Module A-D: Cycles                   | sensor.senec_bms_cycles_a - sensor.senec_bms_cycles_d                                                 | no                 | values seams to be not plausible                                                            |
| Fan LV-Inverter                              | binary_sensor.senec_fan_inv_lv                                                                        | no                 | looks like that lala.cgi currently does not provide valid data                              |
| Fan HV-Inverter                              | binary_sensor.senec_fan_inv_hv                                                                        | no                 | looks like that lala.cgi currently does not provide valid data                              |
| House consumed                               | sensor.senec_house_total_consumption                                                                  | yes                | "temp" not available since SENEC has decided to remove statistics data from the lala.cgi    | 
| Solar generated                              | sensor.senec_solar_total_generated                                                                    | yes                | "temp" not available since SENEC has decided to remove statistics data from the lala.cgi    |
| Battery charged                              | sensor.senec_battery_total_charged                                                                    | yes                | "temp" not available since SENEC has decided to remove statistics data from the lala.cgi    |
| Battery discharged                           | sensor.senec_battery_total_discharged                                                                 | yes                | "temp" not available since SENEC has decided to remove statistics data from the lala.cgi    |
| Grid Imported                                | sensor.senec_grid_total_import                                                                        | yes                | "temp" not available since SENEC has decided to remove statistics data from the lala.cgi    |
| Grid Exported                                | sensor.senec_grid_total_export                                                                        | yes                | "temp" not available since SENEC has decided to remove statistics data from the lala.cgi    |
| Wallbox I-IV total charged                   | sensor.senec_wallbox_1_energy - sensor.senec_wallbox_4_energy                                         | no                 | "temp" not available since SENEC has decided to remove statistics data from the lala.cgi    |
| Wallbox (All) allow intercharge              | switch.wallbox_allow_intercharge                                                                      | no                 | requires additional WebAPI to be configured                                                 |
| Wallbox I-IV MODE (Locked/Fastest/Optimized) | select.senec_wallbox_1_mode - select.senec_wallbox_4_mode                                             | no                 | requires additional WebAPI to be configured                                                 |
| Wallbox I-IV State                           | sensor.senec_wallbox_1_state - select.senec_wallbox_1_state                                           | no                 |                                                                                             |
| Wallbox I-IV Power                           | sensor.senec_wallbox_1_power - sensor.senec_wallbox_4_power                                           | no                 |                                                                                             |
| Wallbox I-IV EV Connected                    | sensor.senec_wallbox_1_ev_connected - sensor.senec_wallbox_4_ev_connected                             | no                 |                                                                                             |
| Wallbox I-IV L1 charging Current             | sensor.senec_wallbox_1_l1_charging_current - sensor.senec_wallbox_4_l1_charging_current               | no                 |                                                                                             |
| Wallbox I-IV L2 charging Current             | sensor.senec_wallbox_1_l2_charging_current - sensor.senec_wallbox_4_l2_charging_current               | no                 |                                                                                             |
| Wallbox I-IV L3 charging Current             | sensor.senec_wallbox_1_l3_charging_current - sensor.senec_wallbox_4_l3_charging_current               | no                 |                                                                                             |
| Wallbox I-IV MIN charging Current            | sensor.senec_wallbox_1_min_charging_current - sensor.senec_wallbox_4_min_charging_current             | no                 |                                                                                             |
| Wallbox I-IV set ICMAX                       | number.senec_wallbox_1_set_icmax - number.senec_wallbox_4_set_icmax                                   | no                 | requires additional WebAPI to be configured - value can only be changed in mode 'optimized' |
| Wallbox I-IV Phase L1 used                   | binary_sensor.senec_wallbox_1_l1_used - binary_sensor.senec_wallbox_4_l1_used                         | no                 |                                                                                             |
| Wallbox I-IV Phase L2 used                   | binary_sensor.senec_wallbox_1_l2_used - binary_sensor.senec_wallbox_4_l2_used                         | no                 |                                                                                             |
| Wallbox I-IV Phase L3 used                   | binary_sensor.senec_wallbox_1_l3_used - binary_sensor.senec_wallbox_4_l3_used                         | no                 |                                                                                             |
| Wallbox I-IV Smart Charge active (by mode)   | binary_sensor.senec_wallbox_1_smart_charge_active - binary_sensor.senec_wallbox_4_smart_charge_active | no                 |                                                                                             |
| Wallbox I-IV is locked (by mode)             | binary_sensor.senec_wallbox_1_prohibit_usage - binary_sensor.senec_wallbox_4_prohibit_usage           | no                 |                                                                                             |
| Socket 1&2 already switched today            | binary_sensor.senec_sockets_1_already_switched & binary_sensor.senec_sockets_2_already_switched       | no                 |                                                                                             |
| Socket 1&2 power on                          | binary_sensor.senec_sockets_1_power_on & binary_sensor.senec_sockets_2_power_on                       | no                 |                                                                                             |
| Socket 1&2 permanent on                      | switch.senec_sockets_1_force_on & switch.senec_sockets_2_force_on                                     | no                 |                                                                                             |
| Socket 1&2 automatic enable                  | switch.senec_sockets_1_enable & switch.senec_sockets_2_enable                                         | no                 |                                                                                             |
| Socket 1&2 use timer                         | switch.senec_sockets_1_use_time & switch.senec_sockets_2_use_time                                     | no                 |                                                                                             |
| Socket 1&2 lower limit (W)                   | number.senec_sockets_1_lower_limit & number.senec_sockets_2_lower_limit                               | no                 |                                                                                             |
| Socket 1&2 upper limit (W)                   | number.senec_sockets_1_upper_limit & number.senec_sockets_2_upper_limit                               | no                 |                                                                                             |
| Socket 1&2 time limit                        | number.senec_sockets_1_time_limit & number.senec_sockets_2_time_limit                                 | no                 |                                                                                             |
| Socket 1&2 switch on hour                    | number.senec_sockets_1_switch_on_hour & number.senec_sockets_2_switch_on_hour                         | no                 |                                                                                             |
| Socket 1&2 switch on minute                  | number.senec_sockets_1_switch_on_minute & number.senec_sockets_2_switch_on_minute                     | no                 |                                                                                             |
| Socket 1&2 power on time (duration)          | number.senec_sockets_1_power_on_time & number.senec_sockets_2_power_on_time                           | no                 |                                                                                             |

### Web API

The following features and sensors are provided by the Web API Integration. Not all sensors are enabled by default. To enable a disabled function or sensor navigate to Settings -> Devices and Services, select the integration and click "configuration" of the device. In the list you can see the status and have also the option to enable/disable them.

#### Features

The following features are provided by the Web API:

| Feature                   | Description                                                                                                                                                                                                                                                                                                                           | enabled by default |
|---------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------------|
| WEBAPI Spare Capacity     | Current spare capacity in percent with the option to update. Precondition: When you are using "SENEC Backup Power pro" and you are able to see and update the spare capacity at mein-senec.de, than you can read andupdate the spare capacity with this integration.                                                                  | no                 |
| Service: Set Peak Shaving | When using the Web API, you can use the Peak Shaving Service. This service gives you the abilty to switch the Mode (Deactivated, Automatic, Manual). In the manual mode you can define a battery capacity limit, so that the capacity can be used for charging later, as well as a end time - to realease the battery capacity limit. | yes                |

#### Sensors

The following Sensors are provided by the Web API:

| Sensor                             | Description                                                                                        | enabled by default |
|------------------------------------|----------------------------------------------------------------------------------------------------|--------------------|
| WEBAPI Battery Charge Percent      | Current charge level of Battery in percent                                                         | yes                |
| WEBAPI Battery Charge Power        | Current charge power of Battery                                                                    | yes                |
| WEBAPI Battery charged             | Total: Charged power in Battery - This information is needed for the energy dashboard              | yes                |
| WEBAPI Battery Discharge Power     | Current discharge power of Battery                                                                 | yes                |
| WEBAPI Battery discharged          | Total: Discharged power from Battery - This information is needed for the energy dashboard         | yes                |
| WEBAPI Grid Exported               | Total: Power exported to the grid - This information is needed for the energy dashboard            | yes                |
| WEBAPI Grid Exported Power         | Current power exporting to the grid                                                                | yes                |
| WEBAPI Grid Imported               | Total: Power imported from the grid - This information is needed for the energy dashboard          | yes                |
| WEBAPI Grid Imported Power         | Current power imported from the grid                                                               | yes                |
| WEBAPI House consumed              | Total: Amount of power consumed by the House - This information is needed for the energy dashboard | yes                |
| WEBAPI House Power                 | Current power used by the House                                                                    | yes                |
| WEBAPI Solar generated             | Total: Power generated by the Solar - This information is needed for the energy dashboard          | yes                |
| WEBAPI Solar Generated Power       | Current power generated by Solar                                                                   | yes                |
| WEBAPI Grid Exported Limit         | Grid Export Limit in Percent                                                                       | no                 |
| WEBAPI Peak Shaving Mode           | Shows the current Peak Shaving Mode (Deactivated, Automatic, Manual)                               | no                 |
| WEBAPI Peak Shaving Capacity Limit | When using the Manual Peak Shaving Mode this capacity limit will be used for your battery          | no                 |
| WEBAPI Peak Shaving End Time       | When using the Manual Peak Shaving Mode, this time releases the capacity limit for the battery     | no                 |

### SENEC.Connect

What should I say – this currently only seams to work for x4 Systems. There are only a handful of read-only sensors available. __Yes__ it exists & __yes__ it's supported by this Integration. Does it generate extra value? At least for x4 owners this can be a backup, when the WebAPI will stop working for whatever reason.

<a href="wb-control"/></a>

### Wallbox Control

Without this integration, owners of a SENEC wallbox __must__ use the SENEC mobile app to control the wallbox device. This 'remote-control-functionality' implies, that it takes a certain amount of time till a change in the mobile app will be synced with your local device. I was not aware of this 'delay'-situation (since I do not have a wallbox installed – and probably I will not get one from SENEC). At the end of December (2023) I was contacted by Sigurd L. and was asked, if it would be possible to support wallbox control with this SENEC.Home Integration.

The challenge for the integration is that on the one hand, it has to be ensured that the appropriate values in the local SENEC device will be set and make sure, on the other hand, that at the same time, that also the corresponding adjustments will be done in the SENEC Backend infrastructure (where the mobile app is going to make the adjustments). And of course, all that has to be done without any documentation and a really wired mix of parameter names - so please __use this functionality at your own risk!__.

When the Integration would adjust the wallbox setting in the local SENEC device __only__, then these changes will be reverted/overwritten after a short while with the data provided by the central SENEC backend. So this Home Assistant integration will set values in your local SENEC device as well as via the APP-API (web based) __simultaneously__ - so that the central SENEC backend and your local SENEC device are in sync.

Please Note: When you're going to adjust the Wallbox setting via the SENEC mobile app, your local SENEC device will still get synced with these adjustments after a short while (typically 5minutes). In such a case the values in the Home Assistant Integration will be also updated to your 'remote' adjustments.

#### Supported wallbox control features:

- Select the current Wallbox Mode: LOCKED / FASTEST / OPTIMIZED
- When Mode OPTIMIZED is active you can adjust the charging current (IC_MAX)
- When FASTEST is enabled you can switch 'allow intercharge' (use energy from your SENEC battery)

#### Setup requirements

When you want to control your wallbox via Home Assistant and this integration, you need to configure:

1. the __LAN__: `SENEC.Home V3 hybrid/SENEC.Home V3 hybrid duo` or `SENEC.Home V2.1 or older` __and__
2. also the __WebAPI__: `mein-senec.de Portal (usable with all SENEC.Home variants)`

__Only__ if both components are configured the Wallbox Control can work correctly!

---

# There is even more...

Here you will find additional information regarding setup and configuration.

<a href="build-in-inverters"/></a>

## Connecting the internal (build in) SENEC Inverter Hardware to your LAN and use it in HA

The __SENEC.Home V3 hybrid duo__ has build-in two inverters – called LV and HV. This hardware has its own LAN connectors, but they have not been connected during the installation process (I guess by purpose).

### __DO THIS AT YOUR OWN RISK!__

Nevertheless, when you dismount the front and the right-hand side panels, you simply can plug in RJ45 LAN cables into both of the inverter LAN connectors. After a short while you should be able to access the web frontends of the inverters via your browser.

_Don't forget to assign fixed IP's to the additional inverter hardware. You can unplug the LAN cable for a short while to make sure that the inverters will make use of the fixed assigned IP's._

### Position of SENEC.Inverter V3 LV LAN connector

![img|160x90](images/inv_lv.png)
On the front of the device

### Position of SENEC.Inverter V3 HV LAN connector _(hybrid duo only!)_

![img|160x90](images/inv_hv.png)
On the right hand side of the device

### Adding Inverter(s) to your HA

Once you have connected the inverter(s) with your LAN you can add another integration entry to your SENEC Integration in Home Assistant:

1. go to '__Settings__' -> '__Devices & Services__'
2. select the '__SENEC.Home__' integration.
3. there you find the '__Add Entry__' button (at the bottom of the '__Integration entries__' list)
4. select `Internal inverter build into SENEC.Home V3 hybrid/hybrid duo` from the list
5. specify the IP (or hostname) of the inverter you want to add
6. __important:__ assign a name (e.g. _INV_LV_).

Repeat step 3, 4 & 5 of this procedure, if you have build in two inverters into your SENEC.Home.

## Reduce the footprint of your WebAPI integration

When you are using the WebAPI integration, you might like to reduce the footprint of the WebAPI integration at SENECs infrastructure. E.g. after sunset the PV production becomes zero, and so you might want to reduce the frequency in which the integration will query the WebAPI.

> [!NOTE]
> When you want to make use of this feature, you must obviously configure the update interval of the WebAPI integration to your minimum update frequency you would like to use.
> 
> So when you configure the WebAPI integration to update every 10 minutes, and you select `Every 5 minutes` in the Request Throttling Select entity, then the WebAPI integration will still update only every 10 minutes.

### Example automation to reduce the WebAPI footprint when the sun is down

> [!NOTE]
> The select `entity_id` might be different in your ha installation.

```yaml
alias: Reduce WebAPI footprint
description: "When the sun is down, reduce the frequency of the WebAPI polling to 2 hours / and restore it on sunrise to 5 minutes"
triggers:
  - trigger: state
    entity_id:
      - sun.sun
conditions: []
actions:
  - if:
      - condition: sun
        after: sunrise
    then:
      - action: select.select_option
        data:
          option: five_minutes
        target:
          entity_id: select.senec_webapi_request_throttling
  - if:
      - condition: sun
        after: sunset
    then:
      - action: select.select_option
        data:
          option: two_hours
        target:
          entity_id: select.senec_webapi_request_throttling
mode: single
```

Here is the complete list of available options for the WebAPI `request_throttling` select entity:
- no_limit
- one_minute
- five_minutes
- ten_minutes
- fifteen_minutes
- twenty_minutes
- thirty_minutes
- sixty_minutes
- two_hours
- four_hours


## Using the Home Assistant Energy Dashboard

This integration supports Home Assistant's [Energy Management](https://www.home-assistant.io/docs/energy/).
To be able to use the Energy Dashboard __please set up the Web-API first__ or __use the Riemann Sum Integal Platform to create corresponding sensors__.

Please check also the following links for details about the use of the [Riemann Sum Integal Platform (describing the problem a bit more in detail)](https://github.com/marq24/ha-senec-v3/issues/4) and [How to configure Energie Dashboards (after SENEC.Home have been updated to 0825+)](https://github.com/marq24/ha-senec-v3/issues/11).

In the description of the Web-API you will see which sensors you can use for the Energy Dashboard.

Example setup:

![Energy Dashboard Setup](images/energy_dashboard.png)

Resulting energy distribution card:

![Energy Distribution](images/energy_distribution.png)

## In winter: charge your SENEC Battery from grid (when stock price is low)

When your grid supply depends on the hourly electricity price on the stock exchange, then it might be smart in the winter time (when almost no PV power is available) to charge your SENEC system with power from grid. If you are a little bit deeper into HA automations you might like to use my scripts to control the charging and discharging of your battery.

See all the details in the [LOAD YOUR BATTERY_WITH_TIBBER](https://github.com/marq24/ha-senec-v3/blob/main/docs/battery_control/BATTERY_WITH_TIBBER.md).


# Developer information

If you are interested in some details about this implementation and the current known fields you might like to take a look into the [current developer documentation section](docs/DEVELOPER_DOCUMENTATION.md).

# Credits / Kudos

| who                                          | what                                                                                                                                                                                                                                                                                              |
|----------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [@marq24](https://github.com/marq24)         | @marq24 created this fork, e.g. added several sensors and functions and is maintaining the integration.                                                                                                                                                                                           |
| [@mstuettgen](https://github.com/mstuettgen) | Provided the initial WEB-API implementation that was the base for the initial SENEC.Home V4\|P4\|E4 web access.                                                                                                                                                                                   |
| [@io-debug](https://github.com/io-debug)     | Provided the initial developer documentation and added functionality like the spare capacity management.                                                                                                                                                                                          |
| [@mchwalisz](https://github.com/mchwalisz)   | This fork was created from [mchwalisz/home-assistant-senec](https://github.com/mchwalisz/home-assistant-senec)<br/>After some firmware updates in 2023 (by SENEC) this original integration simply does not work any longer - plus: we needed more detailed information and configuration options |

[hacs]: https://github.com/hacs/integration
[hacsbadge]: https://img.shields.io/badge/HACS-Default-blue.svg?style=for-the-badge&logo=homeassistantcommunitystore&logoColor=ccc

[hainstall]: https://my.home-assistant.io/redirect/config_flow_start/?domain=senec
[hainstallbadge]: https://img.shields.io/badge/dynamic/json?style=for-the-badge&logo=home-assistant&logoColor=ccc&label=usage&suffix=%20installs&cacheSeconds=15600&url=https://analytics.home-assistant.io/custom_integrations.json&query=$.senec.total

[ghs]: https://github.com/sponsors/marq24
[ghsbadge]: https://img.shields.io/github/sponsors/marq24?style=for-the-badge&logo=github&logoColor=ccc&link=https%3A%2F%2Fgithub.com%2Fsponsors%2Fmarq24&label=Sponsors

[buymecoffee]: https://www.buymeacoffee.com/marquardt24
[buymecoffeebadge]: https://img.shields.io/badge/buy%20me%20a-coffee-blue.svg?style=for-the-badge&logo=buymeacoffee&logoColor=ccc&link=https%3A%2F%2Fwww.buymeacoffee.com%2Fmarquardt24

[buymecoffee2]: https://buymeacoffee.com/marquardt24/membership
[buymecoffeebadge2]: https://img.shields.io/badge/coffee-subs-blue.svg?style=for-the-badge&logo=buymeacoffee&logoColor=ccc&link=https%3A%2F%2Fbuymeacoffee.com%2Fmarquardt24%2Fmembership

[paypal]: https://paypal.me/marq24
[paypalbadge]: https://img.shields.io/badge/paypal-me-blue.svg?style=for-the-badge&logo=paypal&logoColor=ccc&link=https%3A%2F%2Fpaypal.me%2Fmarq24

[wero]: https://share.weropay.eu/p/1/c/6O371wjUW5
[werobadge]: https://img.shields.io/badge/_wero-me_-blue.svg?style=for-the-badge&logo=data:image/svg%2bxml;base64,PHN2ZwogICByb2xlPSJpbWciCiAgIHZpZXdCb3g9IjAgMCA0Mi4wNDY1MDEgNDAuODg2NyIKICAgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIgo+CiAgPGcKICAgICBjbGlwLXBhdGg9InVybCgjY2xpcDApIgogICAgIHRyYW5zZm9ybT0idHJhbnNsYXRlKC01Ny4zODE4KSI+CiAgICA8cGF0aAogICAgICAgZD0ibSA3OC40MDUxLDMwLjM1NzQgYyAwLDAgLTAuMDE4NSwwIC0wLjAyNzgsMCAtNC4zMTg0LDAgLTcuMzQ2MiwtMi41NzY5IC04LjY0NjEsLTUuOTg4NyBIIDk5LjA2OTggQyA5OS4zMDU3LDIzLjA4NDkgOTkuNDI4MywyMS43NzExIDk5LjQyODMsMjAuNDQxIDk5LjQyODMsOS43NTY3MyA5MS43Mzc1LDAuMDEzODc4NyA3OC40MDUxLDAgdiAxMC41MjcgYyA0LjM0MzksMC4wMTE2IDcuMzQxNiwyLjU4MzcgOC42Mjc2LDUuOTg4NyBoIC0yOS4yOTcgYyAtMC4yMzM2LDEuMjgzNyAtMC4zNTM5LDIuNTk3NiAtMC4zNTM5LDMuOTI3NiAwLDEwLjY5MTMgNy43MDAyLDIwLjQ0MzQgMjAuOTk1NSwyMC40NDM0IDAuMDA5MywwIDAuMDE4NSwwIDAuMDI3OCwwIHYgLTEwLjUyNyB6IgogICAgICAgZmlsbD0iI0NDQ0NDQyIvPgogICAgPHBhdGgKICAgICAgIGQ9Im0gNzguMzc3NCw0MC44ODQ0IGMgMC40NTEsMCAwLjg5NTEsLTAuMDEzOSAxLjMzNDYsLTAuMDM0NyAyLjcwMTcsLTAuMTM2NSA1LjE1MzUsLTAuNjgwMSA3LjMzOTMsLTEuNTU2NyAyLjE4NTgsLTAuODc2NyA0LjEwNTcsLTIuMDgxOCA1LjczODcsLTMuNTM5MSAxLjYzMywtMS40NTczIDIuOTgxNSwtMy4xNjQzIDQuMDI3LC01LjA0NDkgMC45NTA2LC0xLjcwOTQgMS42NDQ1LC0zLjU1OTkgMi4wNzk0LC01LjQ5MTMgSCA4Ni42NzIgYyAtMC4yNDk4LDAuNTE1OCAtMC41NDEzLDEuMDA4NSAtMC44NzQ0LDEuNDY4OCAtMC40NTU2LDAuNjI5MSAtMC45ODk5LDEuMjAwNSAtMS41OTYsMS42OTMyIC0wLjYwNiwwLjQ5MjcgLTEuMjg2LDAuOTA5IC0yLjAzNTQsMS4yMzA2IC0wLjc0OTUsMC4zMjE1IC0xLjU2NiwwLjU0ODIgLTIuNDQ5NSwwLjY2MTUgLTAuNDMwMywwLjA1NTUgLTAuODc0NCwwLjA4NzkgLTEuMzM0NywwLjA4NzkgLTIuNzUwMiwwIC00Ljk3NzYsLTEuMDQ3OCAtNi41NjY3LC0yLjY4NzggbCAtNy45NDc2LDcuOTQ3OCBjIDMuNTM2NiwzLjIyOTIgOC40NDI2LDUuMjY0NyAxNC41MTY2LDUuMjY0NyB6IgogICAgICAgZmlsbD0idXJsKCNwYWludDApIgogICAgICAgc3R5bGU9ImZpbGw6dXJsKCNwYWludDApIiAvPgogICAgPHBhdGgKICAgICAgIGQ9Ik0gNzguMzc3NywwIEMgNjcuMTAxNiwwIDU5Ljg1MDIsNy4wMTMzNyA1Ny45MDcyLDE1LjY2OTEgSCA3MC4wOTcgYyAxLjQ1NzIsLTIuOTgxNyA0LjMyNzcsLTUuMTQyMSA4LjI4MDcsLTUuMTQyMSAzLjE1MDMsMCA1LjU5NTIsMS4zNDYyIDcuMTkzNSwzLjM4MTggTCA5My41OTA1LDUuODg5MiBDIDkwLjAwNzYsMi4zMDE1NSA4NC44NTY1LDAuMDAyMzEzMTIgNzguMzc1MywwLjAwMjMxMzEyIFoiCiAgICAgICBmaWxsPSJ1cmwoI3BhaW50MSkiCiAgICAgICBzdHlsZT0iZmlsbDp1cmwoI3BhaW50MSkiIC8+CiAgPC9nPgogIDxkZWZzPgogICAgPGxpbmVhckdyYWRpZW50CiAgICAgICBpZD0icGFpbnQwIgogICAgICAgeDE9IjkyLjc0MzY5OCIKICAgICAgIHkxPSIxOC4wMjYxOTkiCiAgICAgICB4Mj0iNzQuNzU0NTAxIgogICAgICAgeTI9IjQwLjMxMDIiCiAgICAgICBncmFkaWVudFVuaXRzPSJ1c2VyU3BhY2VPblVzZSI+CiAgICAgIDxzdG9wCiAgICAgICAgIG9mZnNldD0iMC4wMiIKICAgICAgICAgc3RvcC1jb2xvcj0iI0NDQ0NDQyIKICAgICAgICAgc3RvcC1vcGFjaXR5PSIwIi8+CiAgICAgIDxzdG9wCiAgICAgICAgIG9mZnNldD0iMC4zOSIKICAgICAgICAgc3RvcC1jb2xvcj0iI0NDQ0NDQyIKICAgICAgICAgc3RvcC1vcGFjaXR5PSIwLjY2Ii8+CiAgICAgIDxzdG9wCiAgICAgICAgIG9mZnNldD0iMC42OCIKICAgICAgICAgc3RvcC1jb2xvcj0iI0NDQ0NDQyIvPgogICAgPC9saW5lYXJHcmFkaWVudD4KICAgIDxsaW5lYXJHcmFkaWVudAogICAgICAgaWQ9InBhaW50MSIKICAgICAgIHgxPSI2MS4yNzA0MDEiCiAgICAgICB5MT0iMjMuMDE3Nzk5IgogICAgICAgeDI9Ijc5Ljc1NDUwMSIKICAgICAgIHkyPSI0LjUzNDI5OTkiCiAgICAgICBncmFkaWVudFVuaXRzPSJ1c2VyU3BhY2VPblVzZSI+CiAgICAgIDxzdG9wCiAgICAgICAgIG9mZnNldD0iMC4wMiIKICAgICAgICAgc3RvcC1jb2xvcj0iI0NDQ0NDQyIKICAgICAgICAgc3RvcC1vcGFjaXR5PSIwIi8+CiAgICAgIDxzdG9wCiAgICAgICAgIG9mZnNldD0iMC4zOSIKICAgICAgICAgc3RvcC1jb2xvcj0iI0NDQ0NDQyIKICAgICAgICAgc3RvcC1vcGFjaXR5PSIwLjY2Ii8+CiAgICAgIDxzdG9wCiAgICAgICAgIG9mZnNldD0iMC42OCIKICAgICAgICAgc3RvcC1jb2xvcj0iI0NDQ0NDQyIvPgogICAgPC9saW5lYXJHcmFkaWVudD4KICAgIDxjbGlwUGF0aAogICAgICAgaWQ9ImNsaXAwIj4KICAgICAgPHJlY3QKICAgICAgICAgd2lkdGg9IjE3Ny45MSIKICAgICAgICAgaGVpZ2h0PSI0MSIKICAgICAgICAgZmlsbD0iI2ZmZmZmZiIKICAgICAgICAgeD0iMCIKICAgICAgICAgeT0iMCIgLz4KICAgIDwvY2xpcFBhdGg+CiAgPC9kZWZzPgo8L3N2Zz4=

[revolut]: https://revolut.me/marq24
[revolutbadge]: https://img.shields.io/badge/_revolut-me_-blue.svg?style=for-the-badge&logo=revolut&logoColor=ccc&link=https%3A%2F%2Frevolut.me%2Fmarq24

[applepay]: https://revolut.me/marq24
[applepaybadge]: https://img.shields.io/badge/_apple-pay_-blue.svg?style=for-the-badge&logo=applepay&logoColor=ccc&link=https%3A%2F%2Frevolut.me%2Fmarq24

[wise]: https://wise.com/pay/me/matthiasm1046
[wisebadge]: https://img.shields.io/badge/_wise-me_-blue.svg?style=for-the-badge&logo=wise&logoColor=ccc&link=https%3A%2F%2Fwise.com%2Fpay%2Fme%2Fmatthiasm1046
