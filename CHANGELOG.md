# Changelog

Changes to the Home Assistant integration `fichero_printer` in this fork.
Versions follow the `version` in `custom_components/fichero_printer/manifest.json`.

## 0.9.3 – 2026-12-25

### Changed
- The card names the number of copies the same on both printers, and the empty
  A4 preview speaks of a page instead of a label.

## 0.9.2 – 2026-12-25

### Changed
- "Save favorite" and "Print" share a row of their own, on both printers.

### Fixed
- Errors of the card appeared a second time in Home Assistant's own message,
  in English. Only the translated one is shown now.

## 0.9.1 – 2026-12-25

### Fixed
- "Connect" on a printer that was just switched off tried for a minute and then
  showed the Bluetooth library's error text. It now waits up to 15 s for the
  printer to appear and then asks whether it is switched on.

## 0.9.0 – 2026-12-25

### Added
- The card has a button to switch the printer off, next to "Disconnect". It
  asks for a second tap. It is hidden while there is no connection and if the
  "Switch off" button entity is disabled.

## 0.8.0 – 2026-12-25

### Added
- The printer is switched off when nothing was printed for 30 minutes. The
  connection kept it awake until now. The time is a number entity and a
  setting under Configure, separate for each printer; 0 leaves it on. It also
  stays on while charging.

## 0.7.1 – 2026-12-25

### Fixed
- "Switch off" failed on a D11s that does not answer the idle time query in the
  documented two bytes. Other forms are understood now. If the answer stays
  unclear, the printer is switched off anyway and set to 20 minutes afterwards.

## 0.7.0 – 2026-12-25

### Added
- Button "Switch off". The printers have no command for it, so their idle time
  is set to one minute and the connection is closed; the printer then switches
  itself off. The next connection restores the idle time.

## 0.6.3 – 2026-12-25

### Changed
- Wi-Fi security in actions is now `wpa`, `wep` or `nopass`, as Home Assistant
  requires for translated options. `WPA` and `WEP` keep working.
- Manifest category, and the brand icon in the expected size.

## 0.6.2 – 2026-12-25

### Fixed
- D11s: a label printed right after connecting, for example after an A4 page,
  lost its first rows or stayed blank. Labels now wait until the link is 6 s
  old; on a link that is already up nothing changes.

## 0.6.1 – 2026-12-25

### Fixed
- With a D11s and an A4 printer, a label sent while a page was printing went
  out at the same time over the same Bluetooth adapter. Jobs of all Fichero
  printers now wait for each other.
- D11s: a label the printer reports as discarded or stopped (no paper, cover
  open) is now an error instead of a finished print.

## 0.6.0 – 2026-12-25

### Added
- Button "Feed paper": the D11s advances to the next label, the A4 printer
  feeds by its feed setting (20 mm if that is 0).
- Button "Test print": one sample with an icon and the time; on the A4 printer
  also a heading and umlauts.
- Sensor "Last print": when the last print finished, kept across restarts.

## 0.5.11 – 2026-12-23

### Changed
- A4 printer: by default, a page now goes out in one piece and the paper is
  fed with the printer's feed command. A full A4 page printed correctly this
  way on a FICHERO_6181. Settings saved earlier stay as they are.

### Fixed
- Wrong explanations in the entries for 0.5.5 to 0.5.7, corrected there: the
  printer does read the full row count, print several rasters in one job and
  feed on `10 FF F0`. The pages that broke off arrived at 3 to 15 rows per
  second. The printer prints about 80, so it most likely ran out of data.

## 0.5.10 – 2026-12-23

### Added
- A4 printer: "Long pages" can also send the whole page in one piece, and the
  new setting "Feed method" can use the printer's feed command instead of
  blank rows.

### Fixed
- A4 printer: any message from the printer counted as the end of a page,
  including the notices it sends while printing. The integration now waits
  for the actual confirmation.

## 0.5.9 – 2026-12-23

### Fixed
- A4 printer: faint dotted copies of rows from about 12 mm (95 rows) earlier
  appeared in the second half of each band. The printer ran out of data and
  printed what was still in its ring buffer. The transfer pause now defaults
  to 0 ms, which keeps it supplied; a band also goes out in about 3 s
  instead of 6.5 s.

## 0.5.8 – 2026-12-23

### Changed
- A4 printer: about 5 s less per 30 mm band. The printer never answers the
  enable and paper-type commands, and the stop command is only answered once
  the band is printed, so the long waits for replies are gone.
- A4 printer: bands end on a blank row where possible, so the seam between
  two print jobs falls between lines of text instead of through them.

## 0.5.7 – 2026-12-22

### Fixed
- A4 printer: with the bands of 0.5.6 in one job, the printer printed the
  first lines and stopped. Each band now goes out as its own print job and the
  next one starts once the printer confirms the previous band. (Correction in
  0.5.11: several bands in one job do print.)

### Added
- A4 setting "Long pages": one job per band (default) or all bands in one job.

## 0.5.6 – 2026-12-22

### Fixed
- A4 printer: a 1355-row page broke off after the first few millimetres. Pages
  now go out as raster bands of 240 rows. (Correction in 0.5.11: the number of
  rows was not the cause.)

## 0.5.5 – 2026-12-22

### Fixed
- A4 printer: pages took over a minute when the label printer was connected
  at the same time (6 s instead of 85 s for the same strip without it). Other
  Fichero printers now leave the Bluetooth adapter during an A4 job and
  reconnect afterwards; printing a label meanwhile still works.
- A4 printer: the feed after a page now uses blank rows, because the
  `10 FF F0` feed command seemed to have no effect. (Correction in 0.5.11: it
  does feed.)

## 0.5.4 – 2026-12-22

### Fixed
- A4 printer: after a Home Assistant restart BlueZ could report the default
  23-byte MTU, so pages went out in 20-byte packets, took minutes and were
  dropped by the printer. The integration now asks BlueZ for the link's real
  MTU and sends up to 200 bytes per packet again.
- The transfer pause now applies per 200 bytes instead of per packet, so a
  link that really only takes small packets keeps the printer's data rate.

## 0.5.3 – 2026-12-22

### Fixed
- A4 printer: the end of a print stayed inside the printer. Every page is now
  followed by a feed past the tear bar (setting, 20 mm by default). First
  successful prints on a FICHERO_6181 with the Fichero app's job sequence and
  1648-dot rows.

## 0.5.2 – 2026-12-22

### Added
- A4 settings for the job sequence (Fichero app or web tool), the row width
  (1632, 1648 or 1680 dots) and the packet mode (fast or confirmed), so the
  printer's variant can be found without restarting Home Assistant. The default
  is now the Fichero app's sequence with 1648-dot rows.

## 0.5.1 – 2026-12-22

### Fixed
- A4 printer: the first test page transferred but stayed blank. Jobs now follow
  the web tool for this printer (continuous paper mode, 1632-dot rows), send
  packets no larger than the Bluetooth link takes, pause 20 ms between them and
  stop with an error when the printer reports discarded data.

### Added
- A4 settings for the Bluetooth channel and the pause between packets, to try
  without restarting Home Assistant; printer replies are logged at debug level.

## 0.5.0 – 2026-12-22

### Added
- Support for the Fichero A4 printer (FICHERO_6181, Action 3216789) on roll
  paper: pages with headings, lists, checkboxes, lines, icons, emoji, QR codes,
  barcodes and full-width images, at a chosen font size.
- PDF printing on the A4 printer (`pdf`, `pdf_data`, `pdf_pages`); the PDF
  renderer is installed on first use.
- To-do lists as print content (`todo_entity`, `todo_completed`) on both
  printers.
- A4 settings and entities: print density (five levels), page margin and
  default font size.
- The card shows A4 pages with the paper length, font size buttons and chips
  for PDFs and to-do lists.

### Changed
- A printer is matched by its model: a D11s entry no longer connects to
  another Fichero printer nearby, and an entry without an address remembers
  the printer it first connects to.
- The printer's write and notify channel is found from its services, with a
  fallback for unknown layouts; connection errors list the services found.
- The print action is called "Print" and its alignment and dithering defaults
  depend on the printer.

## 0.4.2 – 2026-12-16

### Added
- Label length buttons in the card, 30 mm and 50 mm by default. They set the
  label length entity, and the card option `label_lengths` (also in the card
  editor) chooses which lengths are offered.

## 0.4.1 – 2026-12-01

### Added
- Alignment for content that does not fill the label: `align` (`left`,
  `center`, `right`) and `valign` (`top`, `middle`, `bottom`) on
  `fichero_printer.print_label` and in the preview. Lines of multi-line text
  follow the horizontal alignment.
- Alignment buttons in the card; the choice is remembered in the browser.

### Changed
- The Wi-Fi security option `WPA` is labelled "WPA2/WPA3", since it covers
  WPA, WPA2 and WPA3 networks.

## 0.4.0 – 2026-12-01

### Added
- Battery sensor and binary sensors for charging, paper out and cover open.
- Battery level and charging state in the card header.
- Printer state is read on connect, after each print and every 60 seconds
  while connected.

## 0.3.3 – 2026-12-01

### Fixed
- Images loaded from a URL could be cut off ("image file is truncated").

## 0.3.2 – 2026-12-01

### Added
- Wi-Fi QR codes: a Wi-Fi button in the card (with network name
  suggestions from Wi-Fi sensors) and the `wifi_ssid`, `wifi_password`,
  `wifi_security` and `wifi_hidden` fields on `print_label`.

## 0.3.1 – 2026-12-01

### Added
- Icon picker in the card with printed previews, Material Design Icons and
  Material Symbols, and German search terms.

## 0.3.0 – 2026-12-01

### Added
- Image printing from the card, a URL, a `/local/` or allowed file, or a
  camera or image entity, with dithering on or off. `[img]` places the
  image within the text.

## 0.2.2 – 2026-11-26

### Added
- Gap calibration as a button and as the `fichero_printer.calibrate_gap`
  action, for printers that feed blank labels.

## 0.2.1 – 2026-11-26

### Added
- Print offset, label length and density as entities, so they can be
  changed from a dashboard or an automation.

## 0.2.0 – 2026-11-26

### Added
- Inline icons (`[mdi:…]`, `[m3o:…]`), emoji, QR codes (`[qr:…]`) and
  Code 128 barcodes (`[barcode:…]`).
- Card with live preview, favourites and German translation.
- Options for print offset, density and label length.

### Changed
- The SwitchBot used to power the printer is optional.
- After a disconnect the printer stays disconnected, so other apps can use it.
- Printer errors are translated, and "printer not found" is kept short.

## 0.1.14

Upstream version this fork is based on.
