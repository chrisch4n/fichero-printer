# fichero-printer

[![Open your Home Assistant instance and open this repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=jonathan-shc&repository=fichero-printer&category=integration)

Web GUI, Python CLI, and protocol documentation for the Fichero D11s thermal label printer.

See [CHANGELOG.md](CHANGELOG.md) for what changed in each version.

Blog post: [Reverse Engineering Action's Cheap Fichero Labelprinter](https://blog.dbuglife.com/reverse-engineering-fichero-label-printer/)

The [Fichero](https://www.action.com/nl-nl/p/3212141/fichero-labelprinter/) is a cheap Bluetooth thermal label printer sold at Action. Internally it's an AiYin D11s made by Xiamen Print Future Technology. The official app is closed-source and doesn't expose the protocol, so this project reverse-engineers it from the decompiled APK.

## The printer

- 96px wide printhead, 203 DPI
- Prints 1-bit raster images onto self-adhesive labels (14mm x 30mm default)
- Connects via BLE or Classic Bluetooth SPP
- 18500 Li-Ion battery (1200mAh), USB-C charging
- Bluetooth names: `FICHERO_5836`, `D11s_`

## Why not just use the app?

The Fichero app (`com.lj.fichero`) asks for 26 permissions. For a label printer. The notable ones:

```
ACCESS_FINE_LOCATION         Your precise GPS location
ACCESS_COARSE_LOCATION       Your approximate location
CAMERA                       Your camera
READ_EXTERNAL_STORAGE        Your files
WRITE_EXTERNAL_STORAGE       Your files (write)
READ_MEDIA_IMAGES            Your photos
INTERNET                     Full internet access
ACCESS_WIFI_STATE            Your WiFi info
CHANGE_WIFI_STATE            Change your WiFi settings
CHANGE_WIFI_MULTICAST_STATE  Multicast on your network
AD_ID                        Your advertising ID
ACCESS_ADSERVICES_AD_ID      More ad tracking
ACCESS_ADSERVICES_ATTRIBUTION  Ad attribution tracking
BIND_GET_INSTALL_REFERRER    Where you installed from
```

Some of these are reasonable. The location permissions exist because of how Android handles Bluetooth. Bluetooth signals can reveal where you physically are, think retail stores using Bluetooth beacons to track which aisle you're standing in. So Android won't let any app scan for Bluetooth devices unless it also has location permission. That's not the app being sneaky. That's Android being cautious.

The camera makes sense too. The app lets you scan barcodes and photograph things to print on labels.

The WiFi permissions are baggage from the underlying SDK. It powers over 159 different printer models, some of which connect over WiFi. The Fichero doesn't use WiFi at all, but the permissions are baked into the shared code.

Then there are four permissions that have nothing to do with printing. Your advertising ID is a unique number assigned to your phone that follows you across every app, letting ad networks build a profile of what you do. The app also wants ad attribution tracking (which apps you installed after seeing an ad) and your install referrer (how you found the app store listing). That's a label printer quietly feeding your activity to an ad network.

The package name is `com.lj.fichero` but the SDK inside is from a company called LuckPrinter (`com.luckprinter.sdk_new`). The app is what's called a white-label product: a generic app rebranded with the Fichero name and logo. The same codebase runs receipt printers, A4 thermal printers, and industrial label makers. It supports 159+ printer models across four manufacturers. Your little label printer's app is just a skin on top.

One more reason to ditch the app and talk to the printer directly.

## Web GUI

Try it at https://0xmh.github.io/fichero-printer/ - a full label designer with text, images, barcodes, QR codes, and drag-and-drop canvas editing. Built with Svelte 5 and Fabric.js, ported from the NiimBlue project (MIT).

Click the Bluetooth icon, pair with the printer, and start designing. Labels save to browser localStorage. Export as JSON or PNG.

Requires Web Bluetooth, so Chrome/Edge/Opera only. Firefox and Safari don't support it.

## CLI Setup

Requires Python 3.10+ and uv. Turn on the printer and run:

```
uv run fichero info
```

This auto-discovers the printer via BLE scan. To skip scanning on subsequent runs, find your printer's address from the scan output and save it:

```
export FICHERO_ADDR=AA:BB:CC:DD:EE:FF
```

You can also pass it per-command:

```
uv run fichero --address AA:BB:CC:DD:EE:FF info
```

## CLI Usage

```
uv run fichero --help
```

### Printing

```
uv run fichero text "Hello World"
uv run fichero text "Fragile" --density 2 --copies 3
uv run fichero text "Big Label" --font-size 40 --label-height 180
uv run fichero image label.png
uv run fichero image label.png --density 1 --copies 2
```

Density: 0=light, 1=medium (default), 2=thick.

Text labels accept `--font-size` (default 24) and `--label-height` in pixels (default 240).

### Device info

```
uv run fichero info
uv run fichero status
```

### Settings

```
uv run fichero set density 2
uv run fichero set shutdown 30
uv run fichero set paper gap
```

- `density` - how dark the print is. 0 is faint, 1 is normal, 2 is the darkest. Higher density uses more battery and can smudge on some label stock.
- `shutdown` - how many minutes the printer waits before turning itself off when idle (1-480). Set it higher if you're tired of turning it back on between prints.
- `paper` - what kind of label stock you're using. `gap` is the default, for labels with spacing between them (the printer detects the gap to know where to stop). `black` is for rolls with a black mark between labels. `continuous` is for receipt-style rolls with no markings.

## Library Usage

```python
import asyncio
from fichero import connect, PrinterNotFound

async def main():
    async with connect() as pc:
        info = await pc.get_info()
        print(info)

asyncio.run(main())
```

The package exports `PrinterClient`, `connect`, `PrinterError`, `PrinterNotFound`, `PrinterTimeout`, `PrinterNotReady`, and `PrinterStatus`.

## Home Assistant integration

This repository includes a local Home Assistant custom integration and a bundled
dashboard card for the Fichero/D11s. It can:

- optionally press an existing SwitchBot entity before starting a printer
  session, or simply connect as soon as you switch the printer on by hand;
- connect through Home Assistant's shared Bluetooth scanner (including a
  connectable Bluetooth proxy), or use a configured Bluetooth address;
- automatically wrap text and choose the largest font that fits the configured
  label length and the 96-pixel printhead;
- print inline icons, emoji, QR codes and Code 128 barcodes (see below);
- show a live preview of the label in the dashboard card before printing;
- print 1–100 copies, print today's date, and persist favorite label shortcuts
  in Home Assistant;
- show live powering-on, connecting, connected, printing, error, and disconnected
  status; and explicitly connect or disconnect/power off;
- change label length, density, a print offset and the SwitchBot at any time
  under **Configure**, without re-adding the printer. The card, setup and
  actions are available in English and German.

### Icons, emoji, QR codes and barcodes

The label text of the card and of `fichero_printer.print_label` understands
inline tokens:

| Token | Prints |
| --- | --- |
| `[mdi:fridge]` | A [Material Design Icon](https://pictogrammers.com/library/mdi/), inline like a character |
| `[m3o:kitchen]` | A [Material Symbols](https://fonts.google.com/icons) (outlined) icon; names may use `-` or `_` |
| `[qr:https://example.com]` | A QR code, e.g. a link or `WIFI:S:Guest;T:WPA;P:secret;;` |
| `[barcode:4006381333931]` | A Code 128 barcode with its text underneath |

In the card, **Icon** opens a picker that searches both icon sets (English names, plus common German words such as *kühlschrank*) and shows each icon as it prints; tap one to insert it.

Emoji such as 🍕 or ❄️ are printed with the bundled Noto Emoji font. A QR code
or barcode written before the text is placed to its left, otherwise to its
right; the text is fitted into the remaining space:

```yaml
action: fichero_printer.print_label
data:
  config_entry_id: YOUR_CONFIG_ENTRY_ID
  text: "[qr:WIFI:S:Guest;T:WPA;P:secret;;] Guest Wi-Fi"
```

### Alignment

When the content does not fill the label, `align` (`left`, `center`, `right`)
and `valign` (`top`, `middle`, `bottom`) place it; text lines are aligned the
same way among themselves. The card has buttons for both and remembers the
choice in the browser.

### Wi-Fi QR codes

In the card, **Wi-Fi** opens a small form (network name, password, security,
hidden network) that inserts a ready QR code, optionally with the name and
password printed beside it. Network names reported by the Companion app's
Wi-Fi sensors are suggested. In actions, set `wifi_ssid` (and
`wifi_password`, `wifi_security`: `wpa`, `wep` or `nopass`, `wifi_hidden`)
to add the code left of the text:

```yaml
action: fichero_printer.print_label
data:
  config_entry_id: YOUR_CONFIG_ENTRY_ID
  text: Guest Wi-Fi
  wifi_ssid: Guest
  wifi_password: !secret guest_wifi_password
```

Inside a `[qr:…]` or `[barcode:…]` token, write `]` as `\]`.

### Images

Print a picture beside the text, or on its own. In the card, tap **Image** and
choose a file; it is scaled down in the browser. In actions, pass one of:

| Field | Source |
| --- | --- |
| `image` | A URL, a `/local/…` path (the `www` folder) or a file in a folder listed under `allowlist_external_dirs` |
| `image_entity` | The current picture of a `camera.*` or `image.*` entity |
| `image_data` | A base64 image or data URL (used by the card) |

The picture is scaled to the printhead and printed in black and white:
`dither: true` (default) turns grey tones into dot patterns for photos,
`dither: false` uses a plain threshold for logos and line art. Transparent
areas stay white. The picture goes left of the text, or where the text
contains `[img]`:

```yaml
action: fichero_printer.print_label
data:
  config_entry_id: YOUR_CONFIG_ENTRY_ID
  text: "Front door [img]"
  image_entity: camera.front_door
```

### Print offset

Some printers start a label slightly early or late, so the content is not
centred. Set **Print offset (mm)** under **Configure** on the integration:
positive values move everything to the right (in reading direction), negative
values to the left, in 0.5 mm steps.

The print offset, label length and print density are also entities on the
printer's device page (`number.<printer>_print_offset`,
`number.<printer>_label_length`, `select.<printer>_print_density`), so they can
be put on a dashboard or changed by automations. Changes there apply to the
next print without reconnecting.

### Battery, paper and cover

While connected the integration reads the battery level and the printer's
status every minute and after each print: a **Battery** sensor, and binary
sensors for **Charging**, **Paper out** and **Cover open**. They keep the last
reading while the printer is off. The card shows the battery level next to the
connection status.

### Feed, test print and last print

The device page has a **Feed paper** button (next label on the D11s, the feed
set under **Configure** on the A4 printer) and a **Test print** button that
prints one sample with the current settings. The **Last print** sensor holds
the time of the last finished print and keeps it across restarts. The buttons
connect first when needed.

**Switch off** lets the printer switch itself off: there is no command to do it
at once, so its idle time is set to one minute and the Bluetooth connection is
closed. The previous idle time is restored on the next connection. Switch the
printer on by hand and it connects again. If it stays on, for example while
charging, it is connected again after four minutes.

The same happens by itself when nothing was printed for a while: **Switch off
automatically after** is 30 minutes by default, 0 turns this off. Printing,
feeding, calibrating and connecting start the time again. The printer stays on
while it is charging. Prints sent by other integrations are not noticed.

### Blank labels

If the printer keeps feeding blank labels (it lost the gap between labels, for
example after changing the roll), press **Calibrate label gap** on the device
page or call `fichero_printer.calibrate_gap`. It switches the printer to gap
labels and measures the gap again, feeding a label or two. Switch the printer
off and on again afterwards.

### Fichero A4 printer (FICHERO_6181)

The same integration also drives the Fichero A4 thermal printer (Action
3216789, Bluetooth name `FICHERO_6181_BLE`), which prints 204 mm wide rows on a
roll. Add it as a second printer: choose it from the list of nearby
printers or select the model **A4 printer**. Each printer keeps to its own
model, so a D11s entry never connects to the A4 printer and the other way
round; an entry set up without an address remembers the first printer it
connects to.

On the A4 printer `fichero_printer.print_label` lays the content out as a page
instead of fitting it on a label:

* text at a fixed size (`font_size` in points, default from the **Font size**
  setting) with a small Markdown subset: `#`, `##`, `###` headings, `-` lists,
  `1.` numbered lists, `- [ ]` / `- [x]` checkboxes, `---` lines and
  `**bold line**`. Icons and emoji work inline; `[qr:…]`, `[barcode:…]` and
  `[img]` become blocks of their own.
* `image` / `image_entity` span the page width.
* `pdf` (URL, `/local/…` or an allowed file) or `pdf_data`, with `pdf_pages`
  such as `1-3, 5` (at most 20 pages per print). The PDF renderer
  (`pypdfium2`) is installed the first time a PDF is printed.
* `todo_entity` prints the open entries of a to-do list as a checklist;
  `todo_completed: true` adds the ticked ones. This works on labels too.

```yaml
action: fichero_printer.print_label
data:
  config_entry_id: YOUR_CONFIG_ENTRY_ID
  todo_entity: todo.shopping_list
  text: "Weekend shopping"
```

The card adapts: it shows the page preview with the paper length, font size
buttons, a PDF chip and a list chip. Settings: print density (five levels),
page margin, default font size and the feed after printing, plus the Bluetooth
channel, the pause between packets, the packet mode, the job sequence and the
row width for printers that stay blank or skip rows. Tested on a FICHERO_6181:
Fichero app sequence, 1648-dot rows, FF02/FF01 channel, no transfer pause, the
whole page in one piece (up to a full A4 page) and the printer's feed command.
The printer needs the data as fast as it prints, about 80 rows (10 mm) per second.
With slower transfers, pages had faint copies of earlier rows or broke off.
Thermal paper prints on its coated side only; a blank page with a normal feed
usually means the roll is in the wrong way round.

### Install with HACS

Use the **Open in HACS** button above, or add
`https://github.com/jonathan-shc/fichero-printer` as a custom repository with
category **Integration**. Install **Fichero Label Printer**, restart Home
Assistant, and add the integration under **Settings → Devices & services**.

HACS installs releases when available and otherwise installs from this
repository's default branch.

### Manual install

Copy `custom_components/fichero_printer` into the same directory under your Home
Assistant configuration, then restart Home Assistant.

In Home Assistant, go to **Settings → Devices & services → Add integration**, find
**Fichero Label Printer**, and configure:

1. Optionally, the existing SwitchBot `switch`, `button`, or `input_button`
   entity which physically presses the printer button. Leave it empty to switch
   the printer on by hand: Home Assistant connects as soon as it advertises.
2. How long the printer needs after a SwitchBot press before Bluetooth is ready.
3. The physical label length (30 mm by default), density, print offset, and
   whether disconnect should press the SwitchBot again.
4. Optionally, a fixed Bluetooth address. Leave it blank for name-based discovery
   (`FICHERO…` or `D11s_…`) each time a session starts.

All of these except the name and address can be changed later with
**Configure** on the integration. **Disconnect** closes the Bluetooth session and
stops automatic reconnects until the next connect or print request.
The printer stays on. The power button next to it in the card switches the printer
off, after a second tap to confirm.

Add the **Fichero Label Printer** card from the dashboard card picker. With one
printer it discovers the status entity automatically. With multiple printers,
select the desired status entity in the card editor. The card is served and
registered by the integration, so no separate Lovelace resource is needed.

Buttons in the card switch the label length between 30 mm and 50 mm; they set
the printer's label length entity, so automations print on the same length.
Choose other lengths with **Label lengths to choose from** in the card editor:

```yaml
type: custom:fichero-printer-card
label_lengths: [30, 40, 50]
```

> The configured SwitchBot action is treated as a momentary physical press. Make
> sure its press duration is already correct in Home Assistant, as the integration
> deliberately does not change the SwitchBot configuration.

### Bluetooth connection troubleshooting

After a SwitchBot press, the integration waits for the configured startup delay,
then discovers and connects to the printer directly. Connection failures retain
their original diagnostic details instead of a generic wake-up timeout.

For `org.bluez.Error.BREDR.ProfileUnavailable`, BlueZ has selected Bluetooth Classic
instead of BLE. The integration tries setting `org.bluez.Device1.PreferredBearer`
to `le` for this printer on a local adapter and retries once. This optional,
experimental BlueZ property may not be available on every host. If unavailable,
the error explains the required host configuration or BLE proxy alternative.
See the [BlueZ Device API](https://github.com/bluez/bluez/blob/master/doc/org.bluez.Device.rst).

The Home Assistant integration validates both printer GATT characteristics before
reporting a connection. Missing characteristics or stale D-Bus object paths trigger
one cache refresh and reconnection with fresh service discovery. Failed or cancelled
notification setup releases the connection, as does unloading the integration.

If connection problems persist, enable debug logging for
`custom_components.fichero_printer` and `bleak_retry_connector`, reproduce the
failure, and include the exception, Home Assistant version, and whether you use a
local adapter or an ESPHome proxy in your report. Keep other printer apps disconnected
while testing. This recovery does not reset the host Bluetooth adapter or remove
the printer's pairing from BlueZ.

Run the regression suite with `python -m pip install -e . pytest pytest-asyncio
bleak-retry-connector dbus-fast` followed by `python -m pytest -q`.

## TODO

- [ ] Emoji support in CLI text labels (the Home Assistant integration prints emoji with Noto Emoji). The default Pillow font has no emoji glyphs, so they render as squares. Needs two-pass rendering: split text into emoji/non-emoji segments, render emoji with Apple Color Emoji (macOS) or Noto Color Emoji (Linux) using `embedded_color=True`, then composite onto the label.

## Protocol and reverse engineering

See [docs/PROTOCOL.md](docs/PROTOCOL.md) for the full command reference, print sequence, and how this was reverse-engineered.

## License

MIT

The Home Assistant integration bundles third-party fonts under their own
licenses, see `custom_components/fichero_printer/fonts/`: DejaVu Sans
(Bitstream Vera license), Noto Emoji (SIL Open Font License 1.1), Material
Design Icons (Pictogrammers Free License / Apache 2.0) and Material Symbols
(Apache 2.0).
