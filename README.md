# Batocera for Home Assistant

A custom integration that polls the web API built into Batocera's EmulationStation (port `1234`). It shows what game is playing and lets Home Assistant control the console.

## Entities

| Entity | Description |
| --- | --- |
| `sensor.<name>_current_game` | Name of the running game (unknown when nothing is running). Its picture is the box art. Attributes: system, genre, developer, publisher, release date, players, rating, emulator/core, ROM path, play count, game time, media URLs. |
| `sensor.<name>_current_system` | Full name of the running game's system (e.g. *Super Nintendo Entertainment System*), with the system logo as its picture. |
| `binary_sensor.<name>_game_running` | On while a game is running. |
| `binary_sensor.<name>_idle` | On when no game, scraper, content install or update is running. |
| `button.<name>_kill_emulator` | Kill the running emulator. |
| `button.<name>_reload_games` | Reload gamelists. |
| `button.<name>_restart` / `_quit_emulationstation` | Restart Batocera / quit ES (disabled by default). |

When the console is off or ES isn't running, the entities become **unavailable**.

### Events
- `batocera_game_started`: `name`, `system`, `system_fullname`, `path`, `game_id`, `host`, `entry_id`
- `batocera_game_stopped`: `game_id`, `host`, `entry_id`

Detection works by polling, so events arrive up to one poll interval late (10 s by default, configurable in the integration options).

### Services
- `batocera.notify`: popup notification in ES (`message`)
- `batocera.message_box`: modal message box in ES (`message`)
- `batocera.launch_game`: launch a ROM by path (`path`, e.g. `/userdata/roms/snes/Game.sfc`)

Each one takes an optional `config_entry_id`. Without it, the service targets every Batocera instance.

> `notify` and `message_box` are drawn by EmulationStation itself, so they **only appear in the ES menus, not over a running game**. Use `binary_sensor.<name>_game_running` (off) as a condition if the message matters.

## Setup

1. **Enable remote access on Batocera.** By default, ES only answers on `127.0.0.1`. On the console, go to
   *Main menu → System settings → Frontend developer options → Enable public web API access*, then restart ES.
   To check it worked: `curl http://batocera.local:1234/runningGame`
2. **Install:** copy `custom_components/batocera` into your HA `config/custom_components/`, or add this repo to HACS as a custom repository (type: Integration). Then restart Home Assistant.
3. Go to *Settings → Devices & services → Add integration → Batocera* and enter the host (and port, if it isn't 1234).

> The web API has no authentication. Once public access is on, anyone on your LAN can use it.
> Game artwork URLs point directly at `http://<batocera>:1234/...`, so the browser viewing your dashboard must be able to reach Batocera.

## Example automations

```yaml
automation:
  - alias: Dim lights when a game starts
    trigger:
      - platform: event
        event_type: batocera_game_started
    action:
      - service: light.turn_on
        target: { entity_id: light.living_room }
        data: { brightness_pct: 20 }

  - alias: Restore lights when the game ends
    trigger:
      - platform: event
        event_type: batocera_game_stopped
    action:
      - service: light.turn_on
        target: { entity_id: light.living_room }
        data: { brightness_pct: 100 }

  # Messages only show in the ES menus, so only send them when no game is running.
  - alias: Doorbell notice on Batocera
    trigger:
      - platform: state
        entity_id: binary_sensor.front_doorbell
        to: "on"
    condition:
      - condition: state
        entity_id: binary_sensor.batocera_game_running
        state: "off"
    action:
      - service: batocera.notify
        data:
          message: "Someone is at the door"
```
