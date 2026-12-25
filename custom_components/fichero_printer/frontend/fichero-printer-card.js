const STRINGS = {
  en: {
    title: "Label printer",
    connect: "Connect",
    disconnect: "Disconnect",
    powerOff: "Switch off",
    powerOffConfirm: "Really off?",
    powerOffDone: "The printer switches off in about 2 minutes",
    placeholder: "Text for your label, e.g. [mdi:fridge] Milk",
    copies: "Copies",
    multiline: "Multiline",
    multilineHint: "Keep line breaks as typed",
    print: "Print",
    printing: "Printing…",
    printDate: "Print date",
    saveFavorite: "Save favorite",
    favorites: "Favorites — tap to print",
    removeFavorite: "Remove favorite",
    insert: "Insert",
    icon: "Icon",
    date: "Date",
    preview: "Preview",
    previewEmpty: "Type something to see the label",
    previewEmptyA4: "Type something to see the page",
    help: "Icons: [mdi:fridge] or [m3o:kitchen] · QR: [qr:https://…] · Barcode: [barcode:12345] · Emoji work too · An image goes left, or where you write [img]",
    image: "Image",
    alignment: "Alignment",
    aligns: { left: "Left", center: "Centre", right: "Right", top: "Top", middle: "Middle", bottom: "Bottom" },
    battery: "Battery",
    charging: "Charging",
    wifi: "Wi-Fi",
    wifiName: "Network name (SSID)",
    wifiPassword: "Password",
    wifiShow: "Show password",
    wifiSecurity: { WPA: "WPA2/WPA3", WEP: "WEP", nopass: "Open" },
    wifiHidden: "Hidden network",
    wifiText: "Print name and password beside it",
    wifiInsert: "Insert",
    wifiMissing: "Enter the network name",
    iconSearch: "Search icons, e.g. fridge",
    iconSuggested: "Suggestions",
    iconNone: "No icon found",
    iconMore: (shown, total) => `${shown} of ${total} – refine the search`,
    close: "Close",
    dither: "Dither (photos)",
    ditherHint: "Grey tones become dot patterns. Off: pure black and white for logos and line art.",
    removeImage: "Remove image",
    imageError: "This file could not be read as an image",
    missing: "No Fichero printer status entity found.",
    entity: "Printer status entity",
    titleField: "Title",
    labelLengthsField: "Label lengths to choose from (mm)",
    labelLength: "Label",
    titleA4: "A4 printer",
    placeholderA4: "# Shopping list\n- [ ] Milk\n- [ ] Bread",
    helpA4: "# Heading · - List · - [ ] Checkbox · --- Line · Icons [mdi:fridge], QR [qr:…], barcode [barcode:…] and emoji work too · Images span the page width",
    fontSize: "Size",
    pdf: "PDF",
    pdfPages: "Pages, e.g. 1-3",
    pdfTooBig: "This PDF is too big to upload from here (at most 2.8 MB). Put it in config/www and print it with the action and pdf: /local/…",
    removePdf: "Remove PDF",
    todo: "List",
    todoCompleted: "Include done",
    removeTodo: "Remove list",
    noTodo: "No to-do lists found",
    paper: (cm) => `about ${cm} cm of paper`,
    states: {
      disconnected: "Disconnected",
      powering_on: "Powering on",
      connecting: "Connecting",
      connected: "Connected",
      printing: "Printing",
      calibrating: "Calibrating",
    },
  },
  de: {
    title: "Etikettendrucker",
    connect: "Verbinden",
    disconnect: "Trennen",
    powerOff: "Ausschalten",
    powerOffConfirm: "Wirklich aus?",
    powerOffDone: "Der Drucker geht in etwa 2 Minuten aus",
    placeholder: "Text für dein Etikett, z. B. [mdi:fridge] Milch",
    copies: "Anzahl",
    multiline: "Mehrzeilig",
    multilineHint: "Zeilenumbrüche beibehalten",
    print: "Drucken",
    printing: "Druckt…",
    printDate: "Datum drucken",
    saveFavorite: "Als Favorit",
    favorites: "Favoriten — antippen zum Drucken",
    removeFavorite: "Favorit entfernen",
    insert: "Einfügen",
    icon: "Icon",
    date: "Datum",
    preview: "Vorschau",
    previewEmpty: "Tippe einen Text, um das Etikett zu sehen",
    previewEmptyA4: "Tippe einen Text, um die Seite zu sehen",
    help: "Icons: [mdi:fridge] oder [m3o:kitchen] · QR: [qr:https://…] · Barcode: [barcode:12345] · Emojis gehen auch · Ein Bild steht links oder dort, wo du [img] schreibst",
    image: "Bild",
    alignment: "Ausrichtung",
    aligns: { left: "Links", center: "Zentriert", right: "Rechts", top: "Oben", middle: "Mitte", bottom: "Unten" },
    battery: "Akku",
    charging: "Lädt",
    wifi: "WLAN",
    wifiName: "WLAN-Name (SSID)",
    wifiPassword: "Passwort",
    wifiShow: "Passwort anzeigen",
    wifiSecurity: { WPA: "WPA2/WPA3", WEP: "WEP", nopass: "Offen" },
    wifiHidden: "Verstecktes Netz",
    wifiText: "Name und Passwort daneben drucken",
    wifiInsert: "Einfügen",
    wifiMissing: "Bitte den WLAN-Namen eingeben",
    iconSearch: "Icon suchen, z. B. kühlschrank",
    iconSuggested: "Vorschläge",
    iconNone: "Kein Icon gefunden",
    iconMore: (shown, total) => `${shown} von ${total} – Suche verfeinern`,
    close: "Schließen",
    dither: "Rastern (Fotos)",
    ditherHint: "Graustufen werden zu Punktmustern. Aus: reines Schwarz-Weiß für Logos und Strichgrafiken.",
    removeImage: "Bild entfernen",
    imageError: "Die Datei konnte nicht als Bild gelesen werden",
    missing: "Keine Statusentität eines Fichero-Druckers gefunden.",
    entity: "Statusentität des Druckers",
    titleField: "Titel",
    labelLengthsField: "Etikettenlängen zur Auswahl (mm)",
    labelLength: "Etikett",
    titleA4: "A4-Drucker",
    placeholderA4: "# Einkaufsliste\n- [ ] Milch\n- [ ] Brot",
    helpA4: "# Überschrift · - Liste · - [ ] Checkbox · --- Linie · Icons [mdi:fridge], QR [qr:…], Barcode [barcode:…] und Emojis gehen auch · Bilder nehmen die Seitenbreite ein",
    fontSize: "Größe",
    pdf: "PDF",
    pdfPages: "Seiten, z. B. 1-3",
    pdfTooBig: "Das PDF ist zu groß für den Upload hier (höchstens 2,8 MB). Lege es nach config/www und drucke es mit der Aktion und pdf: /local/…",
    removePdf: "PDF entfernen",
    todo: "Liste",
    todoCompleted: "Erledigte mitdrucken",
    removeTodo: "Liste entfernen",
    noTodo: "Keine Todo-Listen gefunden",
    paper: (cm) => `etwa ${cm} cm Papier`,
    states: {
      disconnected: "Getrennt",
      powering_on: "Schaltet ein",
      connecting: "Verbinde",
      connected: "Verbunden",
      printing: "Druckt",
      calibrating: "Misst Lücke ein",
    },
  },
};

// Label lengths offered as buttons unless the card configures label_lengths.
const DEFAULT_LABEL_LENGTHS = [30, 50];

const ALIGN_BUTTONS = [
  ["align", "left", "mdi:format-align-left"],
  ["align", "center", "mdi:format-align-center"],
  ["align", "right", "mdi:format-align-right"],
  ["valign", "top", "mdi:format-vertical-align-top"],
  ["valign", "middle", "mdi:format-vertical-align-center"],
  ["valign", "bottom", "mdi:format-vertical-align-bottom"],
];

// The printhead is 96 dots high; twice that keeps detail for scaling down.
const IMAGE_MAX_HEIGHT = 192;
const IMAGE_MAX_WIDTH = 1600;
// The A4 printhead is 1648 dots wide; pages are sent as JPEG to stay small.
const A4_IMAGE_MAX_WIDTH = 1648;
const A4_IMAGE_MAX_HEIGHT = 3200;
// Home Assistant's websocket takes messages up to 4 MB, base64 adds a third.
const PDF_MAX_BYTES = 2.8 * 1024 * 1024;
const A4_FONT_SIZES = [10, 12, 14, 18, 24];
// Switching off takes a second tap within this time; a double tap is no answer.
const CONFIRM_MS = 4000;
const DOUBLE_TAP_MS = 400;

const INSERTS = [
  { key: "image", icon: "mdi:image-outline" },
  { key: "icon", icon: "mdi:emoticon-outline" },
  { key: "qr", icon: "mdi:qrcode", label: "QR", text: "[qr:]", cursor: 4 },
  { key: "wifi", icon: "mdi:wifi" },
  { key: "barcode", icon: "mdi:barcode", label: "Barcode", text: "[barcode:]", cursor: 9 },
  { key: "date", icon: "mdi:calendar-today" },
  { key: "todo", icon: "mdi:format-list-checks" },
  { key: "pdf", icon: "mdi:file-pdf-box", a4: true },
];

// Renderer messages from the integration, translated for the preview line.
const ERRORS_DE = [
  [/^No image to print for \[img\]$/, "Für [img] ist kein Bild ausgewählt"],
  [/^Wi-Fi name cannot be empty$/, "Der WLAN-Name fehlt"],
  [/^Only one image fits on a label$/, "Es passt nur ein Bild auf ein Etikett"],
  [/^Not a readable image: (.+)$/, "Kein lesbares Bild: $1"],
  [/^The image is larger than 10 MB$/, "Das Bild ist größer als 10 MB"],
  [/^(Could not connect to the printer: )?Printer not found - is it switched on\?$/, "Drucker nicht gefunden – ist er eingeschaltet?"],
  [/^Could not connect to the printer: (.+)$/, "Keine Verbindung zum Drucker: $1"],
  [/^Printer is not ready \(paper, cover, heat, or status error\)$/, "Drucker nicht bereit (Papier, Deckel, Hitze oder Statusfehler)"],
  [/^Printer did not respond$/, "Der Drucker antwortet nicht"],
  [/^Unknown icon: (.+)$/, "Unbekanntes Icon: $1"],
  [/^Text cannot fit on this label$/, "Der Text passt nicht auf das Etikett"],
  [/^Text cannot be empty$/, "Kein Text"],
  [/^QR content is too long for this label$/, "Der QR-Inhalt ist zu lang für das Etikett"],
  [/^Barcode content is too long for this label$/, "Der Barcode ist zu lang für das Etikett"],
  [/^Barcodes support printable ASCII characters only$/, "Barcodes können nur einfache Zeichen (ASCII) enthalten"],
  [/^(qr|barcode) content cannot be empty$/, "Inhalt für $1 fehlt"],
  [/^Label text is limited to (\d+) characters$/, "Höchstens $1 Zeichen"],
  [/^Label text is too long \(at most (\d+) characters\)$/, "Höchstens $1 Zeichen auf einem Etikett"],
  [/^PDF documents can only be printed on the A4 printer$/, "PDFs druckt nur der A4-Drucker"],
  [/^Nothing to print(: .*)?$/, "Nichts zu drucken"],
  [/^The list (.+) has no entries to print$/, "Die Liste $1 hat keine Einträge"],
  [/^The file is not a PDF$/, "Die Datei ist kein PDF"],
  [/^The file is not a readable PDF: (.+)$/, "Das PDF ist nicht lesbar: $1"],
  [/^Could not install (.+) for PDF printing: (.+)$/, "PDF-Unterstützung ($1) konnte nicht installiert werden: $2"],
  [/^The PDF has no page (.+) \(it has (\d+)\)$/, "Das PDF hat keine Seite $1 (nur $2)"],
  [/^At most (\d+) pages per print.*$/, "Höchstens $1 Seiten pro Druck – Seiten auswählen, z. B. 1-5"],
  [/^The (PDF|image) is larger than (\d+) MB$/, "Die Datei ist größer als $2 MB"],
  [/^The document is too long for one print$/, "Das Dokument ist zu lang für einen Druck"],
  [/^The image is too tall to print$/, "Das Bild ist zu hoch zum Drucken"],
  [/^Printer stopped: (.+)$/, "Drucker hat abgebrochen: $1"],
  [/^The printer is already off or out of reach$/, "Der Drucker ist schon aus oder außer Reichweite"],
  [/^The printer did not accept the shorter switch-off time$/, "Der Drucker hat das Ausschalten nicht angenommen"],
  [/^Font size must be between (\d+) and (\d+) pt$/, "Schriftgröße zwischen $1 und $2 pt"],
];

function translateError(message, lang) {
  if (lang !== "de") return message;
  for (const [pattern, replacement] of ERRORS_DE) {
    if (pattern.test(message)) return message.replace(pattern, replacement);
  }
  return message;
}

// Wi-Fi QR text as phone cameras read it, made safe for a [qr:...] token.
function wifiToken(ssid, password, security, hidden) {
  const escape = (text) => text.replace(/([\\;,:"])/g, "\\$1");
  let payload = `WIFI:T:${security};S:${escape(ssid)};`;
  if (security !== "nopass") payload += `P:${escape(password)};`;
  if (hidden) payload += "H:true;";
  return `[qr:${(payload + ";").replace(/]/g, "\\]")}]`;
}

function language(hass) {
  const lang = (hass?.locale?.language || hass?.language || "en").toLowerCase();
  return lang.startsWith("de") ? "de" : "en";
}

function today(lang) {
  const now = new Date();
  const dd = String(now.getDate()).padStart(2, "0");
  const mm = String(now.getMonth() + 1).padStart(2, "0");
  return lang === "de" ? `${dd}.${mm}.${now.getFullYear()}` : `${dd}-${mm}-${now.getFullYear()}`;
}

class FicheroPrinterCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._text = "";
    this._copies = 1;
    this._multiline = false;
    this._image = null; // { data, name }
    this._iconsOpen = false;
    this._iconSet = "mdi";
    this._iconQuery = "";
    this._iconCache = new Map();
    this._caret = null;
    this._dither = true;
    this._align = "center";
    this._alignA4 = "left";
    this._valign = "middle";
    this._fontSize = null; // A4: null = the printer's font size setting
    this._pdf = null; // { data, name, pages }
    this._todo = null; // { entity, completed }
    this._busy = false;
    this._confirmSince = null; // first tap on "Switch off"
    this._confirmTimer = null;
    this._hiddenFavorites = new Set();
    this._previewTimer = null;
    this._previewSeq = 0;
    this._previewKey = null;
    this._built = false;
  }

  static getStubConfig() { return {}; }
  static getConfigForm() {
    return {
      schema: [
        { name: "entity", selector: { entity: { domain: "sensor", integration: "fichero_printer" } } },
        { name: "title", selector: { text: {} } },
        {
          name: "label_lengths",
          selector: { select: { multiple: true, custom_value: true, options: ["22", "30", "40", "50"] } },
        },
      ],
      computeLabel: (schema) => {
        const t = STRINGS[language(document.querySelector("home-assistant")?.hass)];
        return { title: t.titleField, label_lengths: t.labelLengthsField }[schema.name] || t.entity;
      },
    };
  }

  setConfig(config) {
    this._config = config || {};
    if (this._built) this._update();
  }

  set hass(hass) {
    this._hass = hass;
    this._t = STRINGS[language(hass)];
    const configured = this._config?.entity;
    this._entityId = configured || Object.keys(hass.states).find((id) => {
      const attributes = hass.states[id].attributes;
      return id.startsWith("sensor.") && attributes.config_entry_id
        && (attributes.model !== undefined || attributes.label_length_mm !== undefined);
    });
    if (!this._built) this._build();
    this._update();
  }

  getCardSize() { return 7; }
  getGridOptions() { return { columns: 12, min_columns: 6 }; }

  get _state() { return this._entityId && this._hass?.states[this._entityId]; }

  get _isA4() { return this._state?.attributes.model === "a4"; }

  _alignment(kind) {
    if (kind === "valign") return this._valign;
    return this._isA4 ? this._alignA4 : this._align;
  }

  _setAlignment(kind, value) {
    const key = kind === "valign" ? "valign" : this._isA4 ? "alignA4" : "align";
    this[`_${key}`] = value;
    const storage = { valign: "fichero-printer-valign", alignA4: "fichero-printer-a4-align", align: "fichero-printer-align" };
    try { localStorage.setItem(storage[key], value); } catch (err) { /* no storage */ }
  }

  _todoEntities() {
    return Object.keys(this._hass?.states || {}).filter((id) => id.startsWith("todo.")).sort();
  }

  // Content options shared by the preview and the print request.
  _contentData() {
    const data = { align: this._alignment("align") };
    if (this._isA4) {
      if (this._fontSize) data.font_size = this._fontSize;
      if (this._pdf) {
        data.pdf_data = this._pdf.data;
        if (this._pdf.pages.trim()) data.pdf_pages = this._pdf.pages.trim();
      }
    } else {
      Object.assign(data, { multiline: this._multiline, valign: this._valign });
    }
    if (this._todo) Object.assign(data, { todo_entity: this._todo.entity, todo_completed: this._todo.completed });
    return data;
  }

  _hasContent(text) {
    return Boolean(text.trim() || this._image || (this._isA4 && this._pdf) || this._todo);
  }

  _labelLengths() {
    const raw = this._config?.label_lengths ?? DEFAULT_LABEL_LENGTHS;
    const values = (Array.isArray(raw) ? raw : String(raw).split(","))
      .map((value) => Math.round(Number(value)))
      .filter((value) => Number.isFinite(value) && value >= 10 && value <= 100);
    return [...new Set(values)].sort((a, b) => a - b);
  }

  // The label length number entity of the same printer, from the entity registry.
  _labelLengthEntity() {
    const entities = this._hass?.entities || {};
    const device = entities[this._entityId]?.device_id;
    if (!device) return undefined;
    const numbers = Object.values(entities).filter(
      (entry) => entry.device_id === device && entry.entity_id.startsWith("number."),
    );
    const match = numbers.find((entry) => entry.translation_key === "label_length")
      || numbers.find((entry) => (this._hass.states[entry.entity_id]?.attributes.min ?? -1) >= 10);
    return match?.entity_id;
  }

  // The "Switch off" button entity of the same printer, unless it is disabled.
  _powerOffEntity() {
    const entities = this._hass?.entities || {};
    const device = entities[this._entityId]?.device_id;
    if (!device) return undefined;
    return Object.values(entities).find((entry) => entry.device_id === device
      && entry.entity_id.startsWith("button.") && entry.translation_key === "power_off")?.entity_id;
  }

  _endConfirm() {
    clearTimeout(this._confirmTimer);
    this._confirmSince = null;
  }

  async _powerOffTapped() {
    const entityId = this._powerOffEntity();
    if (!entityId) return;
    if (this._confirmSince === null) {
      this._confirmSince = Date.now();
      this._confirmTimer = setTimeout(() => { this._endConfirm(); this._update(); }, CONFIRM_MS);
      this._update();
      return;
    }
    if (Date.now() - this._confirmSince < DOUBLE_TAP_MS) return;
    this._endConfirm();
    if (await this._run("button", "press", { entity_id: entityId })) this._notify(this._t.powerOffDone);
  }

  async _setLabelLength(mm) {
    const entityId = this._labelLengthEntity();
    if (!entityId) return;
    try {
      await this._hass.callService("number", "set_value", { entity_id: entityId, value: mm }, undefined, false);
    } catch (error) {
      this._notify(translateError(error?.message || String(error), language(this._hass)));
    }
  }

  _escape(value) {
    return String(value ?? "").replace(/[&<>'"]/g, (char) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;",
    })[char]);
  }

  _notify(message) {
    const event = new Event("hass-notification", { bubbles: true, composed: true });
    event.detail = { message };
    this.dispatchEvent(event);
  }

  async _call(service, data = {}) {
    const state = this._state;
    if (!state) return false;
    return this._run("fichero_printer", service, { config_entry_id: state.attributes.config_entry_id, ...data });
  }

  async _run(domain, service, data) {
    this._busy = true;
    this._update();
    try {
      // The card shows the translated error; without "false" Home Assistant adds its own.
      await this._hass.callService(domain, service, data, undefined, false);
      return true;
    } catch (error) {
      this._notify(translateError(error?.message || String(error), language(this._hass)));
      return false;
    } finally {
      this._busy = false;
      this._update();
    }
  }

  _build() {
    const t = this._t;
    this.shadowRoot.innerHTML = `
      <style>
        [hidden] { display: none !important; }
        ha-card { padding: 16px; display: flex; flex-direction: column; gap: 12px; }
        .missing { padding: 4px; }
        .heading { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
        .title { display: flex; align-items: center; gap: 10px; min-width: 0; }
        .title ha-icon { color: var(--state-icon-color, var(--primary-color)); }
        h2 { font-size: 1.15rem; font-weight: 500; margin: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
        .status { display: flex; align-items: center; gap: 6px; font-size: .85rem; color: var(--secondary-text-color); }
        .battery { display: inline-flex; align-items: center; gap: 2px; margin-left: 6px; }
        .battery ha-icon { --mdc-icon-size: 16px; }
        .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--error-color, #db4437); flex: none; }
        .dot.on { background: var(--success-color, #43a047); }
        .dot.busy { background: var(--warning-color, #ffa600); animation: pulse 1s infinite alternate; }
        @keyframes pulse { to { opacity: .35; } }
        button { cursor: pointer; border: 0; border-radius: 999px; padding: 8px 14px; font: inherit; font-weight: 500;
          display: inline-flex; align-items: center; gap: 6px; color: var(--primary-text-color);
          background: var(--secondary-background-color); }
        button ha-icon { --mdc-icon-size: 18px; }
        button.primary { color: var(--text-primary-color, #fff); background: var(--primary-color); padding: 10px 18px; }
        button.ghost { background: transparent; border: 1px solid var(--divider-color); }
        .power { display: flex; align-items: center; gap: 8px; flex: none; }
        #powerOff { padding: 8px 10px; }
        #powerOff.confirm { padding: 8px 14px; }
        button.off { color: var(--error-color, #db4437); border-color: color-mix(in srgb, var(--error-color, #db4437) 50%, transparent); }
        button.off.confirm { color: #fff; background: var(--error-color, #db4437); }
        button:disabled { opacity: .55; cursor: wait; }
        .error { padding: 10px 12px; color: var(--error-color, #db4437); border-radius: 10px;
          background: color-mix(in srgb, var(--error-color, #db4437) 10%, transparent); }
        .preview { display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 14px 8px;
          border-radius: 12px; background: color-mix(in srgb, var(--primary-text-color) 6%, transparent); }
        .label { position: relative; width: min(100%, 360px); background: #fff; border-radius: 8px;
          box-shadow: 0 1px 3px rgba(0,0,0,.25); display: flex; align-items: center; justify-content: center;
          aspect-ratio: 30 / 14; overflow: hidden; }
        .label img { width: 100%; image-rendering: pixelated; display: block; }
        .label.page { aspect-ratio: auto; max-height: 460px; overflow-y: auto; align-items: flex-start; border-radius: 4px; }
        .label.page img { image-rendering: auto; }
        .label.page .empty { padding: 40px 12px; }
        .picture select, .picture .pages { min-width: 0; padding: 6px 8px; border: 1px solid var(--divider-color); border-radius: 8px;
          background: var(--card-background-color); color: var(--primary-text-color); font: inherit; font-size: .85rem; }
        .picture select { flex: 1; }
        .picture .pages { width: 9em; }
        .label .empty { color: #8a8a8a; font-size: .85rem; padding: 0 12px; text-align: center; }
        .preview-msg { font-size: .8rem; color: var(--secondary-text-color); min-height: 1em; text-align: center; }
        .preview-msg.bad { color: var(--error-color, #db4437); }
        textarea { box-sizing: border-box; width: 100%; min-height: 64px; resize: vertical;
          border: 1px solid var(--divider-color); border-radius: 10px; padding: 10px 12px;
          background: var(--card-background-color); color: var(--primary-text-color); font: inherit; }
        textarea:focus { outline: 2px solid var(--primary-color); outline-offset: -1px; }
        .chips { display: flex; flex-wrap: wrap; gap: 6px; }
        .chips button { padding: 6px 12px; font-size: .85rem; }
        .help { font-size: .78rem; color: var(--secondary-text-color); line-height: 1.4; }
        .icons { display: flex; flex-direction: column; gap: 8px; padding: 10px; border-radius: 10px;
          border: 1px solid var(--divider-color); }
        .icons-head { display: flex; gap: 8px; align-items: center; }
        .icons-head input { flex: 1; min-width: 0; padding: 8px 10px; border: 1px solid var(--divider-color);
          border-radius: 999px; background: var(--card-background-color); color: var(--primary-text-color); font: inherit; }
        .sets { display: inline-flex; border: 1px solid var(--divider-color); border-radius: 999px; overflow: hidden; flex: none; }
        .sets button { border-radius: 0; background: transparent; padding: 6px 10px; font-size: .8rem; }
        .aligns, .lengths { display: inline-flex; border: 1px solid var(--divider-color); border-radius: 999px; overflow: hidden; }
        .lengths button { border-radius: 0; background: transparent; padding: 6px 12px; font-size: .85rem; }
        .aligns button { border-radius: 0; background: transparent; padding: 6px 9px; }
        .aligns button.on, .lengths button.on { background: var(--primary-color); color: var(--text-primary-color, #fff); }
        .sets button.on { background: var(--primary-color); color: var(--text-primary-color, #fff); }
        .icon-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(64px, 1fr)); gap: 6px;
          max-height: 260px; overflow-y: auto; }
        .icon-grid button { flex-direction: column; gap: 2px; padding: 6px 2px; border-radius: 10px; background: #fff; color: #333; }
        .icon-grid img { width: 32px; height: 32px; }
        .icon-grid span { font-size: .62rem; max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .icons-note { font-size: .78rem; color: var(--secondary-text-color); }
        .wifi { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; padding: 10px; border-radius: 10px;
          border: 1px solid var(--divider-color); align-items: center; }
        .wifi input[type=text], .wifi input[type=password], .wifi select { width: 100%; box-sizing: border-box;
          padding: 8px 10px; border: 1px solid var(--divider-color); border-radius: 10px;
          background: var(--card-background-color); color: var(--primary-text-color); font: inherit; }
        .wifi .wide { grid-column: 1 / -1; }
        .wifi .actions { grid-column: 1 / -1; display: flex; justify-content: flex-end; gap: 8px; }
        .picture { display: flex; align-items: center; gap: 10px; padding: 8px 10px; border-radius: 10px;
          border: 1px solid var(--divider-color); }
        .picture img { width: 44px; height: 44px; object-fit: contain; border-radius: 6px; background: #fff; flex: none; }
        .picture .name { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: .9rem; }
        .picture button { padding: 6px 10px; }
        .row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
        .actions { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
        .actions button { justify-content: center; padding: 10px 12px; }
        .stepper { display: inline-flex; align-items: center; border: 1px solid var(--divider-color); border-radius: 999px; }
        .stepper button { background: transparent; padding: 6px 10px; border-radius: 999px; }
        .stepper span { min-width: 2ch; text-align: center; font-weight: 500; }
        .caption { font-size: .85rem; color: var(--secondary-text-color); }
        label.toggle { display: inline-flex; align-items: center; gap: 6px; color: var(--secondary-text-color); font-size: .9rem; cursor: pointer; }
        .favorites { border-top: 1px solid var(--divider-color); padding-top: 12px; display: flex; flex-direction: column; gap: 8px; }
        .favorite { display: inline-flex; align-items: stretch; border-radius: 999px; overflow: hidden;
          background: var(--secondary-background-color); }
        .favorite button { border-radius: 0; background: transparent; }
        .favorite .remove { padding: 6px 10px; color: var(--secondary-text-color); }
      </style>
      <ha-card>
        <div class="content"></div>
      </ha-card>`;
    const content = this.shadowRoot.querySelector(".content");
    content.style.display = "contents";
    content.innerHTML = `
      <div class="missing" hidden></div>
      <div class="main">
        <div class="heading">
          <div class="title">
            <ha-icon icon="mdi:printer-pos"></ha-icon>
            <div><h2 id="title"></h2><div class="status"><span class="dot"></span><span id="state"></span>
              <span class="battery" id="battery" hidden><ha-icon id="batteryIcon"></ha-icon><span id="batteryText"></span></span></div></div>
          </div>
          <div class="power">
            <button id="connection" class="ghost"></button>
            <button id="powerOff" class="ghost off" hidden><ha-icon icon="mdi:power"></ha-icon><span id="powerOffText" hidden></span></button>
          </div>
        </div>
        <div class="error" id="error" hidden></div>
        <div class="preview">
          <div class="label" id="label"><span class="empty" id="empty"></span><img id="image" alt="" hidden></div>
          <div class="preview-msg" id="previewMsg"></div>
        </div>
        <textarea id="text" maxlength="500"></textarea>
        <div class="chips" id="chips"></div>
        <div class="icons" id="icons" hidden>
          <div class="icons-head">
            <input id="iconQuery" type="search" autocomplete="off">
            <span class="sets"><button data-set="mdi">MDI</button><button data-set="m3o">m3o</button></span>
            <button id="iconsClose" class="ghost" aria-label="">×</button>
          </div>
          <div class="icons-note" id="iconsNote"></div>
          <div class="icon-grid" id="iconGrid"></div>
        </div>
        <div class="wifi" id="wifi" hidden>
          <input class="wide" id="wifiSsid" type="text" list="wifiSsids" autocomplete="off">
          <datalist id="wifiSsids"></datalist>
          <input class="wide" id="wifiPassword" type="password" autocomplete="off">
          <select id="wifiSecurity"><option value="WPA"></option><option value="WEP"></option><option value="nopass"></option></select>
          <label class="toggle"><input id="wifiShow" type="checkbox"> <span id="wifiShowLabel"></span></label>
          <label class="toggle"><input id="wifiHidden" type="checkbox"> <span id="wifiHiddenLabel"></span></label>
          <label class="toggle"><input id="wifiText" type="checkbox" checked> <span id="wifiTextLabel"></span></label>
          <div class="actions">
            <button id="wifiClose" class="ghost"></button>
            <button id="wifiInsert" class="primary"></button>
          </div>
        </div>
        <input type="file" id="file" accept="image/*" hidden>
        <input type="file" id="pdfFile" accept="application/pdf,.pdf" hidden>
        <div class="picture" id="pdfRow" hidden>
          <ha-icon icon="mdi:file-pdf-box"></ha-icon>
          <span class="name" id="pdfName"></span>
          <input class="pages" id="pdfPages" type="text" autocomplete="off">
          <button id="removePdf" class="ghost" aria-label="">×</button>
        </div>
        <div class="picture" id="todoRow" hidden>
          <ha-icon icon="mdi:format-list-checks"></ha-icon>
          <select id="todoEntity"></select>
          <label class="toggle"><input id="todoCompleted" type="checkbox"> <span id="todoCompletedLabel"></span></label>
          <button id="removeTodo" class="ghost" aria-label="">×</button>
        </div>
        <div class="picture" id="picture" hidden>
          <img id="thumb" alt="">
          <span class="name" id="pictureName"></span>
          <label class="toggle" id="ditherWrap"><input id="dither" type="checkbox" checked> <span id="ditherLabel"></span></label>
          <button id="removePicture" class="ghost" aria-label="">×</button>
        </div>
        <div class="help" id="help"></div>
        <div class="row" id="fontRow" hidden>
          <span class="caption" id="fontLabel"></span>
          <span class="lengths" id="fonts"></span>
        </div>
        <div class="row" id="lengthRow">
          <span class="caption" id="lengthLabel"></span>
          <span class="lengths" id="lengths"></span>
        </div>
        <div class="row">
          <span class="caption" id="alignLabel"></span>
          <span class="aligns" id="alignH"></span>
          <span class="aligns" id="alignV"></span>
        </div>
        <div class="row">
          <div class="stepper"><button id="minus" aria-label="-">−</button><span id="copies">1</span><button id="plus" aria-label="+">+</button></div>
          <span class="caption" id="copiesLabel"></span>
          <label class="toggle" id="multilineWrap"><input id="multiline" type="checkbox"> <span id="multilineLabel"></span></label>
        </div>
        <div class="actions">
          <button id="favorite" class="ghost"><ha-icon icon="mdi:star-outline"></ha-icon><span></span></button>
          <button id="print" class="primary"><ha-icon icon="mdi:printer"></ha-icon><span></span></button>
        </div>
        <div class="favorites" id="favorites" hidden></div>
      </div>`;
    const main = content.querySelector(".main");
    main.style.display = "contents";

    const $ = (id) => this.shadowRoot.getElementById(id);
    const text = $("text");
    text.value = this._text;
    const rememberCaret = () => { this._caret = [text.selectionStart, text.selectionEnd]; };
    for (const name of ["select", "keyup", "click", "input"]) text.addEventListener(name, rememberCaret);
    try {
      this._iconSet = localStorage.getItem("fichero-printer-icon-set") || "mdi";
      this._align = localStorage.getItem("fichero-printer-align") || "center";
      this._alignA4 = localStorage.getItem("fichero-printer-a4-align") || "left";
      this._fontSize = Number(localStorage.getItem("fichero-printer-a4-font")) || null;
      this._valign = localStorage.getItem("fichero-printer-valign") || "middle";
    } catch (err) { /* no storage */ }
    for (const [kind, value, icon] of ALIGN_BUTTONS) {
      const button = document.createElement("button");
      button.dataset.kind = kind;
      button.dataset.value = value;
      button.innerHTML = `<ha-icon icon="${icon}"></ha-icon>`;
      button.onclick = () => {
        this._setAlignment(kind, value);
        this._update();
        this._schedulePreview(0);
      };
      $(kind === "align" ? "alignH" : "alignV").appendChild(button);
    }
    $("iconQuery").addEventListener("input", (event) => { this._iconQuery = event.target.value; this._scheduleIcons(); });
    for (const button of this.shadowRoot.querySelectorAll(".sets button")) {
      button.onclick = () => {
        this._iconSet = button.dataset.set;
        try { localStorage.setItem("fichero-printer-icon-set", this._iconSet); } catch (err) { /* no storage */ }
        this._update();
        this._scheduleIcons(0);
      };
    }
    $("iconsClose").onclick = () => { this._iconsOpen = false; this._update(); };
    $("wifiShow").addEventListener("change", (event) => { $("wifiPassword").type = event.target.checked ? "text" : "password"; });
    $("wifiSecurity").addEventListener("change", (event) => { $("wifiPassword").disabled = event.target.value === "nopass"; });
    $("wifiClose").onclick = () => { this._wifiOpen = false; this._update(); };
    $("wifiInsert").onclick = () => this._insertWifi();
    text.addEventListener("input", (event) => { this._text = event.target.value; this._schedulePreview(); });
    $("multiline").addEventListener("change", (event) => { this._multiline = event.target.checked; this._schedulePreview(0); });
    $("minus").onclick = () => { this._copies = Math.max(1, this._copies - 1); this._update(); };
    $("plus").onclick = () => { this._copies = Math.min(100, this._copies + 1); this._update(); };
    $("connection").onclick = () => this._call(this._state?.attributes.connected ? "disconnect" : "connect");
    $("powerOff").onclick = () => this._powerOffTapped();
    $("print").onclick = () => this._print(this._text, true);
    $("file").addEventListener("change", (event) => this._loadPicture(event.target.files?.[0]));
    $("dither").addEventListener("change", (event) => { this._dither = event.target.checked; this._schedulePreview(0); });
    $("removePicture").onclick = () => { this._image = null; $("file").value = ""; this._update(); this._schedulePreview(0); };
    $("favorite").onclick = () => this._call("save_favorite", { text: this._text });
    $("pdfFile").addEventListener("change", (event) => this._loadPdf(event.target.files?.[0]));
    $("pdfPages").addEventListener("input", (event) => {
      if (this._pdf) { this._pdf.pages = event.target.value; this._schedulePreview(600); }
    });
    $("removePdf").onclick = () => { this._pdf = null; $("pdfFile").value = ""; this._update(); this._schedulePreview(0); };
    $("todoEntity").addEventListener("change", (event) => {
      if (this._todo) { this._todo.entity = event.target.value; this._schedulePreview(0); }
    });
    $("todoCompleted").addEventListener("change", (event) => {
      if (this._todo) { this._todo.completed = event.target.checked; this._schedulePreview(0); }
    });
    $("removeTodo").onclick = () => { this._todo = null; this._update(); this._schedulePreview(0); };
    for (const size of A4_FONT_SIZES) {
      const button = document.createElement("button");
      button.dataset.size = size;
      button.textContent = `${size}`;
      button.onclick = () => {
        this._fontSize = size;
        try { localStorage.setItem("fichero-printer-a4-font", String(size)); } catch (err) { /* no storage */ }
        this._update();
        this._schedulePreview(0);
      };
      $("fonts").appendChild(button);
    }

    const chips = $("chips");
    for (const insert of INSERTS) {
      const button = document.createElement("button");
      button.dataset.key = insert.key;
      button.innerHTML = `<ha-icon icon="${insert.icon}"></ha-icon><span></span>`;
      button.onclick = () => this._insert(insert);
      chips.appendChild(button);
    }
    this._built = true;
  }

  _loadPicture(file) {
    if (!file) return;
    const reader = new FileReader();
    reader.onerror = () => this._notify(this._t.imageError);
    reader.onload = () => {
      const img = new Image();
      img.onerror = () => this._notify(this._t.imageError);
      img.onload = () => {
        // Scale down in the browser so only a small file travels to Home Assistant.
        const page = this._isA4;
        const scale = page
          ? Math.min(1, A4_IMAGE_MAX_HEIGHT / img.naturalHeight, A4_IMAGE_MAX_WIDTH / img.naturalWidth)
          : Math.min(1, IMAGE_MAX_HEIGHT / img.naturalHeight, IMAGE_MAX_WIDTH / img.naturalWidth);
        const canvas = document.createElement("canvas");
        canvas.width = Math.max(1, Math.round(img.naturalWidth * scale));
        canvas.height = Math.max(1, Math.round(img.naturalHeight * scale));
        const context = canvas.getContext("2d");
        if (page) {
          // JPEG has no transparency: transparent areas stay paper white.
          context.fillStyle = "#fff";
          context.fillRect(0, 0, canvas.width, canvas.height);
        }
        context.drawImage(img, 0, 0, canvas.width, canvas.height);
        const data = page ? canvas.toDataURL("image/jpeg", 0.88) : canvas.toDataURL("image/png");
        this._image = { data, name: file.name };
        this._update();
        this._schedulePreview(0);
      };
      img.src = reader.result;
    };
    reader.readAsDataURL(file);
  }

  _loadPdf(file) {
    if (!file) return;
    if (file.size > PDF_MAX_BYTES) {
      this._notify(this._t.pdfTooBig);
      this.shadowRoot.getElementById("pdfFile").value = "";
      return;
    }
    const reader = new FileReader();
    reader.onerror = () => this._notify(this._t.imageError);
    reader.onload = () => {
      this._pdf = { data: reader.result, name: file.name, pages: "" };
      this._update();
      this._schedulePreview(0);
    };
    reader.readAsDataURL(file);
  }

  _insert(insert) {
    if (insert.key === "pdf") {
      this.shadowRoot.getElementById("pdfFile").click();
      return;
    }
    if (insert.key === "todo") {
      const lists = this._todoEntities();
      if (!lists.length) {
        this._notify(this._t.noTodo);
        return;
      }
      this._todo = this._todo ? null : { entity: lists[0], completed: false };
      this._update();
      this._schedulePreview(0);
      return;
    }
    if (insert.key === "image") {
      this.shadowRoot.getElementById("file").click();
      return;
    }
    if (insert.key === "wifi") {
      this._wifiOpen = !this._wifiOpen;
      this._update();
      if (this._wifiOpen) this.shadowRoot.getElementById("wifiSsid").focus();
      return;
    }
    if (insert.key === "icon") {
      this._iconsOpen = !this._iconsOpen;
      this._update();
      if (this._iconsOpen) {
        this._scheduleIcons(0);
        this.shadowRoot.getElementById("iconQuery").focus();
      }
      return;
    }
    const snippet = insert.key === "date" ? today(language(this._hass)) : insert.text;
    this._insertText(snippet, insert.key !== "date", insert.cursor, true);
  }

  _insertText(snippet, padBefore = true, cursorOffset = undefined, focus = true) {
    const area = this.shadowRoot.getElementById("text");
    const [start, end] = this._caret || [area.value.length, area.value.length];
    const before = area.value.slice(0, start);
    const pad = padBefore && before && !/\s$/.test(before) ? " " : "";
    area.value = before + pad + snippet + area.value.slice(end);
    const cursor = start + pad.length + (cursorOffset ?? snippet.length);
    if (focus) area.focus();
    area.setSelectionRange(cursor, cursor);
    this._caret = [cursor, cursor];
    this._text = area.value;
    this._schedulePreview();
  }

  _insertWifi() {
    const $ = (id) => this.shadowRoot.getElementById(id);
    const ssid = $("wifiSsid").value.trim();
    if (!ssid) {
      this._notify(this._t.wifiMissing);
      $("wifiSsid").focus();
      return;
    }
    const security = $("wifiSecurity").value;
    const password = security === "nopass" ? "" : $("wifiPassword").value;
    let snippet = wifiToken(ssid, password, security, $("wifiHidden").checked);
    if ($("wifiText").checked) {
      snippet += ` ${ssid}`;
      if (password) {
        // Name and password on their own lines next to the code.
        snippet += `\n${password}`;
        this._multiline = true;
      }
    }
    this._insertText(snippet, true, undefined, true);
    this._wifiOpen = false;
    this._update();
  }

  _scheduleIcons(delay = 250) {
    clearTimeout(this._iconTimer);
    this._iconTimer = setTimeout(() => this._loadIcons(), delay);
  }

  async _loadIcons() {
    const key = `${this._iconSet}|${this._iconQuery.trim().toLowerCase()}`;
    let result = this._iconCache.get(key);
    if (!result) {
      try {
        result = await this._hass.callWS({
          type: "fichero_printer/icons", icon_set: this._iconSet, query: this._iconQuery.trim(), limit: 60,
        });
      } catch (error) {
        this._notify(error?.message || String(error));
        return;
      }
      this._iconCache.set(key, result);
    }
    if (key !== `${this._iconSet}|${this._iconQuery.trim().toLowerCase()}`) return;
    const t = this._t;
    const grid = this.shadowRoot.getElementById("iconGrid");
    const note = this.shadowRoot.getElementById("iconsNote");
    note.textContent = !result.icons.length ? t.iconNone
      : !this._iconQuery.trim() ? t.iconSuggested
      : result.total > result.icons.length ? t.iconMore(result.icons.length, result.total) : "";
    grid.innerHTML = result.icons.map((icon) => `
      <button data-name="${this._escape(icon.name)}" title="${this._iconSet}:${this._escape(icon.name)}">
        <img src="${icon.image}" alt=""><span>${this._escape(icon.name)}</span></button>`).join("");
    grid.querySelectorAll("button").forEach((button) => {
      button.onclick = () => this._insertText(`[${this._iconSet}:${button.dataset.name}] `, true, undefined, false);
    });
  }

  async _print(text, withContent = false) {
    // Favorites print their text alone; the print button adds picture, PDF and list.
    if (withContent ? !this._hasContent(text) : !text.trim()) return;
    const data = { text, copies: this._copies, ...(withContent ? this._contentData() : {}) };
    if (!withContent) {
      data.align = this._alignment("align");
      if (!this._isA4) Object.assign(data, { multiline: this._multiline, valign: this._valign });
      else if (this._fontSize) data.font_size = this._fontSize;
    }
    if (withContent && this._image) Object.assign(data, { image_data: this._image.data, dither: this._dither });
    await this._call("print_label", data);
  }

  _currentPreviewKey() {
    const attributes = this._state?.attributes || {};
    return JSON.stringify([
      this._text, attributes.model, attributes.label_length_mm, attributes.font_size, attributes.margin_mm,
      this._image?.data.length, this._image?.name, this._image && this._dither,
      this._pdf?.name, this._pdf?.data.length, this._todo, this._contentData(),
    ]);
  }

  _schedulePreview(delay = 350) {
    clearTimeout(this._previewTimer);
    this._previewTimer = setTimeout(() => this._refreshPreview(), delay);
  }

  async _refreshPreview() {
    const state = this._state;
    const $ = (id) => this.shadowRoot.getElementById(id);
    if (!state || !this._built) return;
    const key = this._currentPreviewKey();
    if (key === this._previewKey) return;
    this._previewKey = key;
    const t = this._t;
    const image = $("image"), empty = $("empty"), message = $("previewMsg");
    const page = state.attributes.model === "a4";
    $("label").classList.toggle("page", page);
    $("label").style.aspectRatio = page ? "" : `${state.attributes.label_length_mm || 30} / 14`;
    if (!this._hasContent(this._text)) {
      image.hidden = true; empty.hidden = false; empty.textContent = page ? t.previewEmptyA4 : t.previewEmpty;
      message.textContent = ""; message.classList.remove("bad");
      return;
    }
    const seq = ++this._previewSeq;
    try {
      const request = {
        type: "fichero_printer/preview",
        config_entry_id: state.attributes.config_entry_id,
        text: this._text,
        ...this._contentData(),
      };
      if (this._image) Object.assign(request, { image_data: this._image.data, dither: this._dither });
      const result = await this._hass.callWS(request);
      if (seq !== this._previewSeq) return;
      image.src = result.image; image.hidden = false; empty.hidden = true;
      message.textContent = result.length_mm ? t.paper(Math.round(result.length_mm / 10)) : "";
      message.classList.remove("bad");
    } catch (error) {
      if (seq !== this._previewSeq) return;
      message.textContent = translateError(error?.message || String(error), language(this._hass));
      message.classList.add("bad");
    }
  }

  _update() {
    if (!this._built || !this._hass) return;
    const t = this._t;
    const $ = (id) => this.shadowRoot.getElementById(id);
    const state = this._state;
    const missing = this.shadowRoot.querySelector(".missing");
    const main = this.shadowRoot.querySelector(".main");
    if (!state) {
      missing.hidden = false; missing.textContent = t.missing; main.style.display = "none";
      return;
    }
    missing.hidden = true; main.style.display = "contents";
    const connected = state.attributes.connected === true;
    const busyState = ["powering_on", "connecting", "printing", "calibrating"].includes(state.state);
    const a4 = this._isA4;
    $("title").textContent = this._config?.title || (a4 ? t.titleA4 : t.title);
    this.shadowRoot.querySelector(".title ha-icon").setAttribute("icon", a4 ? "mdi:printer" : "mdi:printer-pos");
    $("state").textContent = t.states[state.state] || state.state;
    const dot = this.shadowRoot.querySelector(".dot");
    dot.classList.toggle("on", connected && !busyState);
    dot.classList.toggle("busy", busyState);
    const connection = $("connection");
    connection.textContent = connected ? t.disconnect : t.connect;
    const powerOff = $("powerOff");
    powerOff.hidden = !connected || !this._powerOffEntity();
    if (powerOff.hidden && this._confirmSince !== null) this._endConfirm();
    const confirming = this._confirmSince !== null;
    // The question takes the room of both buttons.
    connection.hidden = confirming;
    powerOff.classList.toggle("confirm", confirming);
    $("powerOffText").hidden = !confirming;
    $("powerOffText").textContent = t.powerOffConfirm;
    powerOff.title = t.powerOff;
    powerOff.setAttribute("aria-label", confirming ? t.powerOffConfirm : t.powerOff);
    // Battery level of the last reading (printers report it while connected).
    const battery = state.attributes.battery;
    $("battery").hidden = battery === null || battery === undefined;
    if (!$("battery").hidden) {
      const level = Math.min(100, Math.max(10, Math.round(battery / 10) * 10));
      const charging = state.attributes.charging === true;
      const icon = charging
        ? (level === 100 ? "mdi:battery-charging-100" : `mdi:battery-charging-${level}`)
        : (level === 100 ? "mdi:battery" : `mdi:battery-${level}`);
      $("batteryIcon").setAttribute("icon", icon);
      $("batteryText").textContent = `${battery} %`;
      $("battery").title = charging ? t.charging : t.battery;
    }
    const error = $("error");
    error.hidden = !state.attributes.last_error;
    error.textContent = translateError(state.attributes.last_error || "", language(this._hass));

    const area = $("text");
    area.placeholder = a4 ? t.placeholderA4 : t.placeholder;
    area.maxLength = a4 ? 20000 : 500;
    area.rows = a4 ? 6 : 2;
    $("help").textContent = a4 ? t.helpA4 : t.help;
    $("copies").textContent = this._copies;
    $("copiesLabel").textContent = t.copies;
    $("multilineWrap").hidden = a4;
    $("alignV").hidden = a4;
    $("fontRow").hidden = !a4;
    if (a4) {
      $("fontLabel").textContent = t.fontSize;
      const current = this._fontSize || Number(state.attributes.font_size) || 12;
      for (const button of $("fonts").children) {
        button.classList.toggle("on", Number(button.dataset.size) === current);
        button.title = `${button.dataset.size} pt`;
      }
    }
    $("multiline").checked = this._multiline;
    $("multilineLabel").textContent = t.multiline;
    $("multilineLabel").parentElement.title = t.multilineHint;
    $("favorite").querySelector("span").textContent = t.saveFavorite;
    $("print").querySelector("span").textContent = this._busy || state.state === "printing" ? t.printing : t.print;
    for (const button of $("chips").children) {
      const insert = INSERTS.find((item) => item.key === button.dataset.key);
      button.querySelector("span").textContent = insert.label || t[insert.key];
      button.hidden = Boolean(insert.a4) && !a4;
    }
    const lengths = this._labelLengths();
    $("lengthRow").hidden = a4 || !lengths.length || !this._labelLengthEntity();
    $("lengthLabel").textContent = t.labelLength;
    if ($("lengths").dataset.key !== lengths.join(",")) {
      $("lengths").dataset.key = lengths.join(",");
      $("lengths").replaceChildren(...lengths.map((mm) => {
        const button = document.createElement("button");
        button.dataset.mm = mm;
        button.textContent = `${mm} mm`;
        button.onclick = () => this._setLabelLength(mm);
        return button;
      }));
    }
    for (const button of $("lengths").children) {
      button.classList.toggle("on", Number(button.dataset.mm) === Number(state.attributes.label_length_mm));
    }
    $("alignLabel").textContent = t.alignment;
    for (const button of this.shadowRoot.querySelectorAll(".aligns button")) {
      button.classList.toggle("on", this._alignment(button.dataset.kind) === button.dataset.value);
      button.title = t.aligns[button.dataset.value];
      button.setAttribute("aria-label", t.aligns[button.dataset.value]);
    }
    $("icons").hidden = !this._iconsOpen;
    $("wifi").hidden = !this._wifiOpen;
    if (this._wifiOpen) {
      $("wifiSsid").placeholder = t.wifiName;
      $("wifiPassword").placeholder = t.wifiPassword;
      for (const option of $("wifiSecurity").options) option.textContent = t.wifiSecurity[option.value];
      $("wifiShowLabel").textContent = t.wifiShow;
      $("wifiHiddenLabel").textContent = t.wifiHidden;
      $("wifiTextLabel").textContent = t.wifiText;
      $("wifiClose").textContent = t.close;
      $("wifiInsert").textContent = t.wifiInsert;
      // Offer the networks the Companion app reports for your phones.
      const ssids = [...new Set(Object.entries(this._hass.states)
        .filter(([id]) => id.startsWith("sensor.") && /(wifi_connection|_ssid)$/.test(id))
        .map(([, entity]) => entity.state)
        .filter((value) => value && !["<not connected>", "unknown", "unavailable"].includes(value)))];
      const list = $("wifiSsids");
      const key = ssids.join("\u0000");
      if (list.dataset.key !== key) {
        list.dataset.key = key;
        list.innerHTML = ssids.map((ssid) => `<option value="${this._escape(ssid)}"></option>`).join("");
      }
    }
    $("iconQuery").placeholder = t.iconSearch;
    $("iconsClose").title = t.close;
    $("iconsClose").setAttribute("aria-label", t.close);
    for (const button of this.shadowRoot.querySelectorAll(".sets button")) {
      button.classList.toggle("on", button.dataset.set === this._iconSet);
    }
    const picture = $("picture");
    picture.hidden = !this._image;
    if (this._image) {
      $("thumb").src = this._image.data;
      $("pictureName").textContent = this._image.name;
      $("dither").checked = this._dither;
      $("ditherLabel").textContent = t.dither;
      $("ditherWrap").title = t.ditherHint;
      $("removePicture").title = t.removeImage;
      $("removePicture").setAttribute("aria-label", t.removeImage);
    }
    $("pdfRow").hidden = !(a4 && this._pdf);
    if (this._pdf) {
      $("pdfName").textContent = this._pdf.name;
      $("pdfPages").placeholder = t.pdfPages;
      if ($("pdfPages").value !== this._pdf.pages) $("pdfPages").value = this._pdf.pages;
      $("removePdf").title = t.removePdf;
      $("removePdf").setAttribute("aria-label", t.removePdf);
    }
    $("todoRow").hidden = !this._todo;
    if (this._todo) {
      const lists = this._todoEntities();
      const select = $("todoEntity");
      const key = lists.join(",");
      if (select.dataset.key !== key) {
        select.dataset.key = key;
        select.innerHTML = lists.map((id) => `<option value="${this._escape(id)}">${this._escape(
          this._hass.states[id]?.attributes.friendly_name || id)}</option>`).join("");
      }
      select.value = this._todo.entity;
      $("todoCompleted").checked = this._todo.completed;
      $("todoCompletedLabel").textContent = t.todoCompleted;
      $("removeTodo").title = t.removeTodo;
      $("removeTodo").setAttribute("aria-label", t.removeTodo);
    }
    const disabled = this._busy;
    for (const id of ["connection", "powerOff", "print", "favorite"]) $(id).disabled = disabled;

    // Favorites: re-render only when the list changes.
    const stored = Array.isArray(state.attributes.favorites) ? state.attributes.favorites : [];
    for (const favorite of this._hiddenFavorites) {
      if (!stored.includes(favorite)) this._hiddenFavorites.delete(favorite);
    }
    const favorites = stored.map((text, index) => ({ text, index })).filter(({ text }) => !this._hiddenFavorites.has(text));
    const favoritesKey = JSON.stringify([favorites, disabled, t.favorites]);
    if (favoritesKey !== this._favoritesKey) {
      this._favoritesKey = favoritesKey;
      const box = $("favorites");
      box.hidden = !favorites.length;
      box.innerHTML = favorites.length ? `<div class="caption">${this._escape(t.favorites)}</div><div class="chips">${favorites.map(({ text, index }) => `
        <span class="favorite"><button class="favorite-print" data-index="${index}" ${disabled ? "disabled" : ""}>${this._escape(text)}</button><button class="remove" title="${this._escape(t.removeFavorite)}" aria-label="${this._escape(t.removeFavorite)}" data-index="${index}" ${disabled ? "disabled" : ""}>×</button></span>`).join("")}</div>` : "";
      box.querySelectorAll(".favorite-print").forEach((button) => {
        button.onclick = () => this._print(stored[Number(button.dataset.index)]);
      });
      box.querySelectorAll(".remove").forEach((button) => {
        button.onclick = async (event) => {
          event.stopPropagation();
          const index = Number(button.dataset.index);
          const favorite = stored[index];
          if (await this._call("delete_favorite", { index })) {
            this._hiddenFavorites.add(favorite);
            this._favoritesKey = null;
            this._update();
          }
        };
      });
    }
    if (this._currentPreviewKey() !== this._previewKey) {
      this._schedulePreview(this._previewKey === null ? 0 : 350);
    }
  }
}

if (!customElements.get("fichero-printer-card")) customElements.define("fichero-printer-card", FicheroPrinterCard);
window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === "fichero-printer-card")) {
  window.customCards.push({
    type: "fichero-printer-card",
    name: "Fichero Printer",
    description: "Print labels (D11s) or A4 pages with icons, emoji, QR codes, barcodes, images, to-do lists and PDFs, with a live preview.",
    preview: true,
  });
}
