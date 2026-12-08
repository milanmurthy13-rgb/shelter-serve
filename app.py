"""ShelterServe: organize service drives for the shelter in one place.

Run with:  streamlit run app.py
"""

import json
import threading
import time
from datetime import datetime
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from drives import ACTIONS, ICONS, TEMPLATES

DATA_FILE = Path(__file__).parent / "data" / "drives.json"

st.set_page_config(page_title="ShelterServe", page_icon="🏠", layout="centered")


# ---------- storage ----------

def load_drives():
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text())
        except json.JSONDecodeError:
            pass
    return [sample_drive()]


def save_drives(drives):
    DATA_FILE.parent.mkdir(exist_ok=True)
    tmp = DATA_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(drives, indent=2))
    tmp.replace(DATA_FILE)  # swap in one step so nobody reads a half-written file


@st.cache_resource
def data_lock():
    """One lock shared by every visitor, so two people can't claim the same spot."""
    return threading.Lock()


def new_drive(drive_type):
    t = TEMPLATES[drive_type]
    return {
        "id": f"d{int(time.time() * 1000):x}",
        "type": drive_type,
        "created": time.time(),
        "example": False,
        "items": [{"name": n, "unit": u, "need": need, "have": have} for n, u, need, have in t["items"]],
        "log": [],
    }


def sample_drive():
    d = new_drive("hygiene")
    d.update(id="sample", example=True, created=time.time() - 6 * 86400)
    d["items"][0]["have"] += 10
    d["items"][2]["have"] += 20
    d["log"] = [{
        "at": time.time() - 5 * 86400,
        "items": {"Toothbrushes": 10, "Deodorant": 20},
        "actions": ["shopping", "delivering"],
        "hours": 2.5,
    }]
    return d


# ---------- helpers ----------

def progress(items):
    need = sum(i["need"] for i in items)
    got = sum(min(i["have"], i["need"]) for i in items)
    return got / need if need else 0.0


def still_needed(item):
    return max(0, item["need"] - item["have"])


def spots_taken(d, action_id):
    return sum(entry["actions"].count(action_id) for entry in d["log"])


def spots_left(d, action):
    return max(0, action["spots"] - spots_taken(d, action["id"]))


def is_urgent(d, item):
    """Still needed, and nobody has donated any to this drive yet."""
    donated = sum(entry["items"].get(item["name"], 0) for entry in d["log"])
    return still_needed(item) > 0 and donated == 0


@st.fragment(run_every=5)
def drive_progress(drive_id, pledge, chosen_ids):
    """Overall bar: half items, half volunteer spots. Re-reads saved data every 5 seconds."""
    d = next((x for x in load_drives() if x["id"] == drive_id), None)
    if d is None:
        return
    items = [{**it, "have": it["have"] + pledge.get(i, 0)} for i, it in enumerate(d["items"])]
    acts = actions_for(d["type"])
    total = sum(a["spots"] for a in acts)
    filled = sum(min(a["spots"], spots_taken(d, a["id"]) + (a["id"] in chosen_ids)) for a in acts)
    item_part = progress(items)
    overall = (item_part + (filled / total if total else 1)) / 2
    st.progress(min(1.0, overall),
                text=f"**Drive progress: {overall:.0%}** · items {item_part:.0%} · "
                     f"volunteer spots {filled} of {total}")
    if pledge or chosen_ids:
        st.caption("Includes your selections, which aren't saved until you confirm.")


def save_help(drive_id, pledge, chosen):
    """Save a contribution only if all of it still fits. Returns False if it doesn't."""
    with data_lock():
        drives = load_drives()
        d = next((x for x in drives if x["id"] == drive_id), None)
        if (d is None
                or any(q > still_needed(d["items"][i]) for i, q in pledge.items())
                or any(spots_left(d, a) < 1 for a in chosen)):
            return False
        for i, q in pledge.items():
            d["items"][i]["have"] += q
        d["log"].append({"at": time.time(),
                         "items": {d["items"][i]["name"]: q for i, q in pledge.items()},
                         "actions": [a["id"] for a in chosen],
                         "hours": sum(a["hours"] for a in chosen)})
        save_drives(drives)
        return True


def icon(name):
    return ICONS.get(name, "🎁")


def item_tiles(names):
    """A row of item names, each with its picture underneath."""
    tiles = "".join(f'<div class="item-tile">{n}<span>{icon(n)}</span></div>' for n in names)
    st.markdown(f'<div class="item-row">{tiles}</div>', unsafe_allow_html=True)


def hero(emoji, title):
    """Colorful banner with the page title."""
    st.markdown(f'<div class="hero"><span class="hero-icon">{emoji}</span>'
                f'<span class="hero-title" role="heading" aria-level="1">{title}</span></div>',
                unsafe_allow_html=True)


def stat_tiles(stats):
    tiles = "".join(f'<div class="stat">{emoji} {label}<b>{value}</b></div>' for emoji, label, value in stats)
    st.markdown(f'<div class="stat-row">{tiles}</div>', unsafe_allow_html=True)


def fmt_date(ts):
    return datetime.fromtimestamp(ts).strftime("%b %-d, %Y")


def actions_for(drive_type):
    food = TEMPLATES[drive_type]["food"]
    return [a for a in ACTIONS if food or not a["food_only"]]


def current_drive():
    return next((d for d in ss.drives if d["id"] == ss.drive_id), None)


def go(view, **extra):
    ss.view = view
    for k, v in extra.items():
        ss[k] = v


def steps(active):
    labels = ["Materials", "Actions", "Impact"]
    parts = []
    for i, label in enumerate(labels):
        if i < active:
            parts.append(f"✓ {label}")
        elif i == active:
            parts.append(f"**:blue-background[{i + 1}. {label}]**")
        else:
            parts.append(f"{i + 1}. {label}")
    st.markdown("  →  ".join(parts))


# ---------- state ----------

ss = st.session_state
if "view" not in ss:
    ss.view = "home"
    ss.drive_id = None
    ss.flash = False
    ss.pledge = {}
ss.drives = load_drives()  # fresh every run, so everyone's pledges show up


# ---------- styling ----------

st.markdown(
    """
    <style>
    /* Colorful, slowly drifting background */
    [data-testid="stApp"] {
        background: linear-gradient(125deg, #a9dcff, #c9f2e4, #fff0b8, #ffd3c2, #dccfff, #a9dcff);
        background-size: 300% 300%;
        animation: drift 40s ease-in-out infinite;
    }
    @keyframes drift {0%, 100% {background-position: 0% 50%;} 50% {background-position: 100% 50%;}}
    [data-testid="stHeader"] {background: transparent;}
    /* Frosted panel behind the page, so text stays easy to read */
    .block-container {max-width: 880px; padding: 2rem 2rem 3rem; margin: 3rem auto 2rem; border-radius: 24px;
                      background: #fff;
                      box-shadow: 0 12px 40px rgba(43, 123, 176, 0.18);}
    [class*="st-key-card_"] {background: #fff; border-radius: 16px;
                             transition: box-shadow 0.2s, transform 0.2s;}
    [class*="st-key-card_"]:hover {box-shadow: 0 6px 18px rgba(43, 123, 176, 0.2); transform: translateY(-2px);}
    /* Cards take turns with the four tile colors */
    [class*="st-key-card_c0_"] {background: #d9eeff;}
    [class*="st-key-card_c1_"] {background: #fff1c4;}
    [class*="st-key-card_c2_"] {background: #d5f5e6;}
    [class*="st-key-card_c3_"] {background: #ffe0d6;}
    [class*="st-key-card_c"] [data-testid="stCaptionContainer"],
    [class*="st-key-card_c"] [data-testid="stCaptionContainer"] p {color: #43535f; opacity: 1;}
    [class*="st-key-card_c"] [role="progressbar"] > div {background-color: rgba(255, 255, 255, 0.85);}
    .hero {display: flex; align-items: center; gap: 1rem; padding: 1.2rem 1.4rem; margin-bottom: 0.5rem;
           border-radius: 18px; background: linear-gradient(100deg, #a9dcff, #c9f2e4 50%, #fff0b8); color: #1c2934;}
    .hero-icon {font-size: 3rem; line-height: 1;}
    .hero-title {font-size: 2.1rem; font-weight: 800; line-height: 1.15;}
    .stat-row {display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.6rem; margin-bottom: 0.75rem;}
    .stat {padding: 0.8rem; border-radius: 14px; text-align: center; color: #1c2934; font-size: 0.85rem;}
    .stat b {display: block; font-size: 1.7rem;}
    .stat:nth-child(1) {background: #d9eeff;} .stat:nth-child(2) {background: #fff1c4;}
    .stat:nth-child(3) {background: #d5f5e6;} .stat:nth-child(4) {background: #ffe0d6;}
    .pill {padding: 0.25rem 0.7rem; border-radius: 1rem; font-size: 0.85rem; font-weight: 600; color: #1c2934;
           background: rgba(255, 255, 255, 0.8); white-space: nowrap;}
    .mini-icons {font-size: 1.5rem; letter-spacing: 0.2rem;}
    .entry {padding: 0.7rem 1rem; margin-bottom: 0.5rem; border-radius: 14px; color: #1c2934;}
    .entry small {color: #43535f;}
    .entry.e0 {background: #d9eeff;} .entry.e1 {background: #fff1c4;}
    .entry.e2 {background: #d5f5e6;} .entry.e3 {background: #ffe0d6;}
    /* Black text on light surfaces, whatever theme the visitor's device or menu picks.
       This has to work without .streamlit/config.toml, which may not be deployed. */
    html, body, [data-testid="stApp"] {color-scheme: light !important;}
    body, body * {color: #000 !important; -webkit-text-fill-color: #000 !important;}
    body [data-testid="stCaptionContainer"], body [data-testid="stCaptionContainer"] *,
    body button:disabled, body button:disabled *, body label, body label * {opacity: 1 !important;}
    body label input {opacity: 0 !important;}
    body [data-testid="stNumberInput"] input {opacity: 1 !important; background: #fff !important;}
    [data-testid="stNumberInputContainer"], [data-testid="stNumberInputContainer"] button {
        background: #fff !important; border-color: #8fb4cf !important;}
    [data-testid="stNumberInputContainer"] svg {fill: #000 !important;}
    .block-container button[data-testid^="stBaseButton-secondary"] {
        background: #fff !important; border: 1px solid #8fb4cf !important;}
    .block-container button[data-testid^="stBaseButton-primary"] {
        background: #7cc4f5 !important; border: 1px solid #2b7bb0 !important;}
    .block-container button[data-testid^="stBaseButton-"]:hover:enabled {border-color: #000 !important;}
    .block-container button[data-testid="stBaseButton-tertiary"] {
        background: transparent !important; border-color: transparent !important;}
    .block-container button:disabled {background: #e8eef3 !important; border: 1px dashed #8a99a5 !important;}
    /* switches and checkboxes */
    [data-testid="stCheckbox"] label > div:not([data-testid="stWidgetLabel"]) {
        background-color: #fff !important; border: 1px solid #55707f !important;}
    [data-testid="stCheckbox"] label:has([role="switch"]) > div:not([data-testid="stWidgetLabel"]) {
        background-color: #a9bac7 !important;}
    [data-testid="stCheckbox"] label:has(input:checked) > div:not([data-testid="stWidgetLabel"]) {
        background-color: #2b7bb0 !important;}
    [data-testid="stCheckbox"] label:has([role="switch"]) > div > div:empty {background-color: #fff !important;}
    [data-testid="stCheckbox"] label:has(input:disabled) > div:not([data-testid="stWidgetLabel"]) {
        background-color: #dde4e9 !important; border-style: dashed !important;}
    [data-testid="stProgressBarTrack"] {background: #d5e6f3 !important;}
    [class*="st-key-card_c"] [data-testid="stProgressBarTrack"] {background: #fff !important;}
    [data-testid="stProgressBarTrack"] > div {background: #2b7bb0 !important;}
    [data-testid="stAlertContainer"] {background: #d9eeff !important;}
    [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) {background: #d5f5e6 !important;}
    [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) {background: #fff1c4 !important;}
    [data-testid="stMarkdownContainer"] .stMarkdownColoredBackground {background: #c4e4fb !important;}
    .block-container hr {border-color: #c5d3de !important;}
    [class*="st-key-card_"] {border-color: #b9cddb !important;}
    [data-testid="stTabs"] button {background: transparent !important;}
    [data-testid="stTabs"] [role="tab"][aria-selected="true"] {font-weight: 700;}
    /* Streamlit's own menu, tooltips and dialogs */
    [data-testid="stMainMenuPopover"], [data-testid="stTooltipContent"], [data-baseweb="popover"] > div,
    [data-baseweb="tooltip"], [role="tooltip"], [role="dialog"], [data-testid="stStatusWidget"] {
        background: #fff !important;}
    [data-testid="stMainMenuPopover"] kbd {background: #eef3f7 !important;}
    @media (max-width: 640px) {.stat-row {grid-template-columns: 1fr 1fr;} .hero-title {font-size: 1.6rem;}}
    .item-row {display: flex; flex-wrap: wrap; gap: 0.6rem; margin: 0.25rem 0 1rem;}
    .item-tile {flex: 1 1 90px; text-align: center; padding: 0.6rem 0.3rem; border-radius: 14px;
                font-size: 0.85rem; font-weight: 600; color: #1c2934;}
    .item-tile:nth-child(4n+1) {background: #d9eeff;}
    .item-tile:nth-child(4n+2) {background: #fff1c4;}
    .item-tile:nth-child(4n+3) {background: #d5f5e6;}
    .item-tile:nth-child(4n) {background: #ffe0d6;}
    .item-tile span {display: block; font-size: 2rem; line-height: 1.4;}
    .item-tile:hover span, .item-emoji:hover {animation: wiggle 0.5s;}
    .item-emoji {display: inline-block; font-size: 1.8rem; line-height: 1.3;}
    @keyframes wiggle {25% {transform: rotate(-12deg);} 75% {transform: rotate(12deg);}}
    @media (max-width: 640px) {.block-container {width: calc(100% - 24px); padding: 1.25rem 1rem 2rem;}}
    @media (prefers-reduced-motion: reduce) {
        [data-testid="stApp"], .item-tile:hover span, .item-emoji:hover {animation: none;}
        [class*="st-key-card_"], [class*="st-key-card_"]:hover {transition: none; transform: none;}
    }
    h1, h2, h3 {letter-spacing: -0.01em;}
    div[data-testid="stMetricValue"] {font-variant-numeric: tabular-nums;}
    .urgent-tag {background: #ff4040; color: #000; font-weight: 700; font-size: 0.75rem;
                 padding: 0.15rem 0.5rem; border-radius: 0.35rem; margin-left: 0.4rem;}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------- top bar ----------

left, right = st.columns([3, 2], vertical_alignment="center")
with left:
    if st.button("🏠 **ShelterServe**", type="tertiary", help="Back to home"):
        go("home", flash=False, pledge={})
        st.rerun()
with right:
    _, r = st.columns([1, 3])
    if r.button(f"Previous drives ({len(ss.drives)})", use_container_width=True,
                type="primary" if ss.view == "previous" else "secondary"):
        go("previous")
        st.rerun()
st.divider()


# ---------- screens ----------

URGENT_TAG = '<span class="urgent-tag">Urgent</span>'


def home():
    st.caption("START A DRIVE")
    st.title("What drive are you creating?")
    st.write("Pick a drive for the shelter. You'll see what's already on hand, "
             "what still needs to be collected, and how you can help.")

    keys = list(TEMPLATES)
    tabs = st.tabs([f"{TEMPLATES[k]['icon']} {TEMPLATES[k]['name']}" for k in keys])
    for key, tab in zip(keys, tabs):
        t = TEMPLATES[key]
        items = [{"need": need, "have": have} for _, _, need, have in t["items"]]
        with tab, st.container(border=True, key=f"card_home_{key}"):
            st.subheader(t["name"])
            st.write(t["blurb"])
            item_tiles([name for name, *_ in t["items"]])
            c = st.columns(4)
            c[0].metric("Items on list", len(items))
            c[1].metric("Need more", sum(i["have"] < i["need"] for i in items))
            c[2].metric("Collected", f"{progress(items):.0%}")
            c[3].metric(t["unit_word"].capitalize(), t["serves"])
            if st.button("Start this drive", key=f"start_{key}", type="primary"):
                d = new_drive(key)
                with data_lock():
                    drives = load_drives()
                    drives.append(d)
                    save_drives(drives)
                go("materials", drive_id=d["id"], flash=False, pledge={})
                st.rerun()


def materials():
    d = current_drive()
    t = TEMPLATES[d["type"]]
    bar = st.container()
    steps(0)
    st.caption(f"{t['name'].upper()} · STARTED {fmt_date(d['created']).upper()}")
    hero(t["icon"], "Ingredients &amp; materials")
    st.write("Tap **I can help** on anything you can bring. Items marked *Need more* matter most.")

    pledge = {}
    for i, it in enumerate(d["items"]):
        enough = it["have"] >= it["need"]
        with st.container(border=True, key=f"card_c{i % 4}_item_{i}"):
            c1, c2, c3 = st.columns([3, 2, 1.4], vertical_alignment="center")
            with c1:
                st.markdown(f"**{it['name']}**" + (URGENT_TAG if is_urgent(d, it) else "")
                            + f'<br><span class="item-emoji">{icon(it["name"])}</span>',
                            unsafe_allow_html=True)
                st.progress(min(1.0, it["have"] / it["need"]),
                            text=f"{it['have']} of {it['need']} {it['unit']}")
            with c2:
                st.markdown('<span class="pill">' + ("✅ Already have enough" if enough else "🙏 Need more")
                            + "</span>", unsafe_allow_html=True)
            still = still_needed(it)
            help_key, qty_key = f"help_{d['id']}_{i}", f"qty_{d['id']}_{i}"
            if enough:
                ss[help_key] = False
            elif help_key not in ss:
                ss[help_key] = i in ss.pledge
            with c3:
                helping = st.toggle("I can help", key=help_key, disabled=enough)
            if helping:
                # Set the amount here so it can never sit above what is needed right now.
                wanted = ss.get(qty_key, ss.pledge.get(i, min(still, 5)))
                ss[qty_key] = min(wanted if wanted is not None else 0, still)
                qty = st.number_input(f"I'll bring ({it['unit']}) · {still} still needed",
                                      min_value=0, max_value=still, step=1, key=qty_key)
                if qty:
                    pledge[i] = qty

    with bar:
        drive_progress(d["id"], pledge, [])

    if st.button("I can help · choose actions →", type="primary"):
        # Widget values are dropped once this screen is gone, so keep the pledge separately.
        ss.pledge = pledge
        go("actions")
        st.rerun()


def actions_screen():
    d = current_drive()
    t = TEMPLATES[d["type"]]
    bar = st.container()
    steps(1)
    st.caption(t["name"].upper())
    hero("🙌", "Available actions")
    st.write("Choose as many as you can take on. Each one shows a typical time commitment.")

    acts = actions_for(d["type"])
    cols = st.columns(3)
    lost = []  # selections other people filled in the meantime
    for n, a in enumerate(acts):
        left = spots_left(d, a)
        act_key = f"act_{d['id']}_{a['id']}"
        if left == 0:
            if ss.get(act_key):
                lost.append(f"{a['name']} is now full")
            ss[act_key] = False
        with cols[n % 3], st.container(border=True, height=270, key=f"card_c{n % 4}_act_{a['id']}"):
            st.markdown(f"#### {a['icon']} {a['name']}")
            st.caption(a["desc"])
            st.markdown(f"**{left} of {a['spots']} spots left**" if left
                        else "<span class=\"pill\">🔒 Full</span>", unsafe_allow_html=True)
            st.checkbox(f"I'll do this · ~{a['hours']:g} hr", key=act_key, disabled=left == 0)

    chosen = [a for a in acts if ss.get(f"act_{d['id']}_{a['id']}")]
    for i, q in list(ss.pledge.items()):
        most = still_needed(d["items"][i])
        if q > most:
            lost.append(f"only {most} {d['items'][i]['name'].lower()} still needed")
            ss.pledge[i] = most
    ss.pledge = {i: q for i, q in ss.pledge.items() if q}
    pledge = ss.pledge
    with bar:
        drive_progress(d["id"], pledge, [a["id"] for a in chosen])
    if lost:
        st.warning("Someone else just helped, so we updated your selections: " + "; ".join(lost)
                   + ". Nothing has been saved yet. Check below, then confirm.")
    hours = sum(a["hours"] for a in chosen)
    units = sum(pledge.values())
    if chosen or units:
        bits = []
        if chosen:
            bits.append(f"**{len(chosen)} action{'s' if len(chosen) > 1 else ''}** · about **{hours:g} hours** of service")
        if units:
            bits.append(f"bringing **{units} item{'s' if units > 1 else ''}**")
        st.info(" · ".join(bits))
    else:
        st.info("No actions selected yet.")

    b1, b2 = st.columns(2)
    if b1.button("← Back to materials"):
        go("materials")
        st.rerun()
    if b2.button("Confirm my help", type="primary", disabled=not (chosen or units), use_container_width=True):
        if lost:
            st.stop()  # let them see what changed before anything is saved
        if not save_help(d["id"], pledge, chosen):
            st.rerun()  # beaten to it: redraw with the new limits and the warning
        # clear this round's selections
        for k in [k for k in ss.keys() if k.startswith((f"help_{d['id']}", f"qty_{d['id']}", f"act_{d['id']}"))]:
            del ss[k]
        go("dashboard", flash=True, pledge={})
        st.rerun()


def dashboard():
    d = current_drive()
    t = TEMPLATES[d["type"]]
    with st.container():
        drive_progress(d["id"], {}, [])
    steps(2)
    if ss.flash:
        st.success("Thanks! Your help was added to this drive.")
    st.caption(f"{t['name'].upper()} · STARTED {fmt_date(d['created']).upper()}"
               + ("  ·  EXAMPLE" if d.get("example") else ""))
    hero("🌟", "Your impact")

    p = progress(d["items"])
    hours = sum(l["hours"] for l in d["log"])
    units = sum(sum(l["items"].values()) for l in d["log"])
    stat_tiles([("🎯", "Drive collected", f"{p:.0%}"),
                ("💛", t["unit_word"].capitalize(), f"{round(t['serves'] * p)} / {t['serves']}"),
                ("🎁", "Items brought", units),
                ("⏰", "Hours of service", f"{hours:g}")])

    left, right = st.columns([1.2, 1])
    with left, st.container(border=True, key="card_c0_progress"):
        st.markdown("#### Collection progress")
        st.progress(p, text=f"{p:.0%} of all items collected")
        short = [i for i in d["items"] if i["have"] < i["need"]]
        if short:
            st.markdown("**Still needed**")
            for i in short:
                st.markdown(f"- {still_needed(i)} {i['unit']} {i['name'].lower()} {icon(i['name'])}"
                            + (URGENT_TAG if is_urgent(d, i) else ""), unsafe_allow_html=True)
        else:
            st.markdown("**Every item is fully stocked.**")
    with right, st.container(border=True, key="card_c1_taken"):
        st.markdown("#### Actions taken")
        acts = actions_for(d["type"])
        counts = {a["name"]: 0 for a in acts}
        for l in d["log"]:
            for aid in l["actions"]:
                name = next(a["name"] for a in ACTIONS if a["id"] == aid)
                counts[name] = counts.get(name, 0) + 1
        data = pd.DataFrame({"Action": list(counts), "Times": list(counts.values())})
        top = max(1, *counts.values())
        st.altair_chart(
            alt.Chart(data, height=220, background="transparent").mark_bar(cornerRadius=6).encode(
                x=alt.X("Times", title=None, scale=alt.Scale(domain=[0, top]),
                        axis=alt.Axis(format="d", tickMinStep=1)),
                y=alt.Y("Action", title=None, sort=None),
                color=alt.Color("Action", legend=None, scale=alt.Scale(
                    domain=[a["name"] for a in ACTIONS],
                    range=["#2b7bb0", "#e8743b", "#2a9d74", "#d9a200", "#8a63c9"])),
            ).configure_axis(labelColor="#000", labelFontSize=12, gridColor="#00000022", domain=False)
            .configure_view(strokeWidth=0), use_container_width=True, theme=None)

    with st.container(border=True, key="card_c2_activity"):
        st.markdown("#### Activity")
        if not d["log"]:
            st.caption("No help logged yet. Go back to the materials list to pitch in.")
        for n, l in enumerate(reversed(d["log"])):
            what = ", ".join(next(f"{a['icon']} {a['name']}" for a in ACTIONS if a["id"] == x)
                             for x in l["actions"]) or "🎁 Donated items"
            if l["items"]:
                what += " · brought " + ", ".join(f"{q} {name.lower()} {icon(name)}" for name, q in l["items"].items())
            st.markdown(f'<div class="entry e{[3, 0, 1][n % 3]}"><b>{what}</b><br>'
                        f"<small>{fmt_date(l['at'])} · {l['hours']:g} hrs</small></div>", unsafe_allow_html=True)

    b1, b2 = st.columns([1, 1.4], vertical_alignment="center")
    if b1.button("Help with this drive again"):
        go("materials", flash=False)
        st.rerun()
    b2.caption("Done? Click the ShelterServe logo to return home.")


def previous():
    st.caption("YOUR HISTORY")
    hero("🗂️", "Previous drives")
    st.write("Every drive you've started. Open one to see where it stands.")
    if not ss.drives:
        st.info("No drives yet. Click the logo and pick a drive to start one.")
        return
    drives = sorted(ss.drives, key=lambda d: d["created"], reverse=True)
    cols = st.columns(2)
    for n, d in enumerate(drives):
        t = TEMPLATES[d["type"]]
        p = progress(d["items"])
        with cols[n % 2], st.container(border=True, key=f"card_c{n % 4}_prev_{d['id']}"):
            st.markdown(f"#### {t['icon']} {t['name']}" + ("  (Example)" if d.get("example") else ""))
            st.caption(f"Started {fmt_date(d['created'])} · {len(d['log'])} contribution"
                       f"{'' if len(d['log']) == 1 else 's'}")
            st.markdown('<span class="mini-icons">' + " ".join(icon(i["name"]) for i in d["items"]) + "</span>",
                        unsafe_allow_html=True)
            need_more = sum(i["have"] < i["need"] for i in d["items"])
            st.progress(p, text=f"{p:.0%} collected · {need_more} items need more")
            if st.button("Open", key=f"open_{d['id']}", use_container_width=True):
                go("dashboard", drive_id=d["id"], flash=False)
                st.rerun()


SCREENS = {"home": home, "materials": materials, "actions": actions_screen,
           "dashboard": dashboard, "previous": previous}
if ss.view in ("materials", "actions", "dashboard") and current_drive() is None:
    ss.view = "home"
SCREENS[ss.view]()
