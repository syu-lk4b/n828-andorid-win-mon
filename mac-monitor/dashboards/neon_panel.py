"""Build and push the "霓虹中控" synthwave dashboard for the wall-mounted iPad mini.

The dashboard is generated here (rather than hand-edited in the HA UI) so the neon
glass styling stays consistent across every card. Re-run after editing to redeploy.

Requires HACS frontend plugins: lovelace-mushroom, lovelace-card-mod.

Usage:
    HA_TOKEN=... python3 neon_panel.py [--dry-run]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import urllib.parse
from typing import Any

import websockets

log = logging.getLogger("neon_panel")

HA_WS = os.environ.get("HA_WS", "ws://192.168.5.50:8123/api/websocket")
DASHBOARD_URL_PATH = "neon-panel"
DASHBOARD_TITLE = "霓虹中控"

Card = dict[str, Any]

# ---------------------------------------------------------------- palette / css

PINK = "#ff2bd6"
VIOLET = "#7a5cff"
CYAN = "#00e5ff"
TEXT = "#f5e9ff"
TEXT_DIM = "#c9b3ff"


def _grid_svg() -> str:
    """Perspective neon floor grid, drawn once as an SVG and used as a background layer."""
    w, h, horizon_x = 1000, 400, 500
    lines = []
    # Rays converging on the horizon centre.
    for i in range(-12, 13):
        x = horizon_x + i * 120
        lines.append(f'<line x1="{horizon_x}" y1="0" x2="{x}" y2="{h}"/>')
    # Horizontal lines, spacing grows towards the viewer.
    y = 6.0
    while y < h:
        lines.append(f'<line x1="0" y1="{y:.1f}" x2="{w}" y2="{y:.1f}"/>')
        y = y * 1.35 + 6
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" preserveAspectRatio="none">'
        f'<g stroke="{PINK}" stroke-opacity="0.35" stroke-width="1.2">{"".join(lines)}</g></svg>'
    )
    return "data:image/svg+xml," + urllib.parse.quote(svg)


VIEW_BACKGROUND = (
    f'url("{_grid_svg()}") center bottom / 100% 38% no-repeat fixed, '
    f"radial-gradient(120% 60% at 50% 105%, {PINK}55 0%, transparent 60%) fixed, "
    "linear-gradient(180deg, #0d0221 0%, #1d0640 55%, #2b0a52 100%) fixed"
)

# Shared glass card look; the jinja block adds a neon glow while the entity is on.
GLASS_CARD_CSS = f"""
ha-card {{
  background: rgba(255,255,255,0.06) !important;
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border: 1px solid rgba(255,120,240,0.35) !important;
  border-radius: 18px !important;
  box-shadow: inset 0 0 18px rgba(122,92,255,0.25) !important;
  --primary-text-color: {TEXT};
  --secondary-text-color: {TEXT_DIM};
  /* Mushroom reads its own vars rather than the HA text colors. */
  --card-primary-color: {TEXT};
  --card-secondary-color: {TEXT_DIM};
  --card-primary-font-size: 15px;
  --card-secondary-font-size: 12px;
  transition: box-shadow .3s, border-color .3s;
  {{% if config.entity and states(config.entity) in ['on','playing','heat','cool','auto','dry','fan_only','heat_cool','cleaning','open'] %}}
  border-color: {PINK} !important;
  box-shadow: 0 0 16px {PINK}99, inset 0 0 18px {VIOLET}66 !important;
  {{% endif %}}
}}
"""

HEADING_CSS = f"""
ha-card {{
  --primary-text-color: {TEXT};
  --secondary-text-color: {TEXT_DIM};
}}
.title p {{
  color: {CYAN} !important;
  letter-spacing: .18em;
  text-shadow: 0 0 8px {CYAN}aa;
}}
"""


def glass(card: Card) -> Card:
    return {**card, "card_mod": {"style": GLASS_CARD_CSS}}


# ---------------------------------------------------------------- card builders


def heading(text: str, icon: str) -> Card:
    return {"type": "heading", "heading": text, "icon": icon, "heading_style": "title", "card_mod": {"style": HEADING_CSS}}


def light(entity: str, name: str) -> Card:
    return glass({
        "type": "custom:mushroom-light-card",
        "entity": entity,
        "name": name,
        "use_light_color": True,
        "show_brightness_control": True,
        "collapsible_controls": True,
        "icon_color": "pink",
        "grid_options": {"columns": 6},
    })


def switch(entity: str, name: str, icon: str) -> Card:
    return glass({
        "type": "custom:mushroom-entity-card",
        "entity": entity,
        "name": name,
        "icon": icon,
        "icon_color": "pink",
        "tap_action": {"action": "toggle"},
        "grid_options": {"columns": 6},
    })


def climate(entity: str, name: str) -> Card:
    return glass({
        "type": "custom:mushroom-climate-card",
        "entity": entity,
        "name": name,
        "hvac_modes": ["cool", "heat", "dry", "off"],
        "show_temperature_control": True,
        "collapsible_controls": True,
        "grid_options": {"columns": 12},
    })


def media(entity: str, name: str) -> Card:
    return glass({
        "type": "custom:mushroom-media-player-card",
        "entity": entity,
        "name": name,
        "use_media_info": True,
        "show_volume_level": False,
        "media_controls": ["play_pause_stop", "next"],
        "volume_controls": ["volume_buttons"],
        "collapsible_controls": True,
        "grid_options": {"columns": 12},
    })


def camera(entity: str, name: str, view: str = "auto") -> Card:
    return glass({
        "type": "picture-entity",
        "entity": entity,
        "name": name,
        "camera_view": view,
        "show_state": False,
        "grid_options": {"columns": 12},
    })


def sensor(entity: str, name: str, icon: str, columns: int = 6) -> Card:
    return glass({
        "type": "custom:mushroom-entity-card",
        "entity": entity,
        "name": name,
        "icon": icon,
        "icon_color": "cyan",
        "grid_options": {"columns": columns},
    })


def section(title: str, icon: str, cards: list[Card], span: int = 1) -> dict[str, Any]:
    return {"type": "grid", "column_span": span, "cards": [heading(title, icon), *cards]}


# ---------------------------------------------------------------- entities

E = {
    "person": "person.steven",
    "phone_batt": "sensor.steven_iphone16pro_battery_level",
    "indoor_temp": "sensor.miaomiaoc_cn_blt_3_1gdgjqvf0k801_t2_temperature_p_2_1",
    "net_down": "sensor.openwrt_router_download_speed",
    "p1s_progress": "sensor.p1s_01p00a392200797_print_progress",
    "p1s_remaining": "sensor.p1s_01p00a392200797_remaining_time",
    "p1s_status": "sensor.p1s_01p00a392200797_print_status",
    "p1s_nozzle": "sensor.p1s_01p00a392200797_nozzle_temperature",
    "tds": "sensor.yunmi_cn_434843955_s21_tds_out_p_4_2",
    "ro_life": "sensor.yunmi_cn_434843955_s21_filter_life_level_p_9_1",
}

LIGHTS = {
    "av_track": ("light.mijia_cn_group_1614512366144671744_group3_s_2_light", "大轨道灯组"),
    "av_main": ("light.mijia_cn_group_1614443731518935040_group3_s_2_light", "主灯"),
    "av_spot": ("light.mijia_cn_group_1613201593720295424_group3_s_2_light", "射灯组"),
    "av_floor": ("light.lemesh_cn_1085505071_wy0c08_s_2_light", "立灯"),
    "av_tvstrip": ("light.lemesh_cn_1007049327_wy0c09_s_2", "电视柜灯带"),
    "av_sync": ("light.zhi_neng_deng_guang_tong_bu_he", "灯光同步盒"),
    "rd_track": ("light.mijia_cn_group_1613155327363461120_group3_s_2_light", "小轨道灯"),
    "rd_spot": ("light.mijia_cn_group_1614602869108027393_group3_s_2_light", "读书射灯组"),
    "wk_well": ("light.lemesh_cn_1093208091_wy0c08_s_2_light", "后采光井灯"),
    "mb_game": ("light.yeelink_cn_361129513_bslamp2_s_2_light", "游戏桌灯"),
    "mb_strip": ("light.yeelink_cn_476348921_stripa_s_2_light", "彩光灯带"),
    "kid_lamp": ("light.yeelink_cn_494682755_lamp9_s_2_light", "儿童房台灯"),
}


def L(key: str) -> Card:
    return light(*LIGHTS[key])


def header_section() -> dict[str, Any]:
    title = {
        "type": "custom:mushroom-title-card",
        "title": "STEVEN · HOME",
        "subtitle": "{{ now().strftime('%H:%M') }} · 室内 {{ states('" + E["indoor_temp"] + "') }}°C",
        "card_mod": {"style": title_style()},
    }
    chips = {
        "type": "custom:mushroom-chips-card",
        "alignment": "end",
        "chips": [
            {"type": "entity", "entity": E["person"], "icon_color": "pink", "content_info": "state"},
            {"type": "entity", "entity": E["phone_batt"], "icon_color": "cyan"},
            {"type": "entity", "entity": E["indoor_temp"], "icon_color": "pink"},
            {"type": "entity", "entity": E["net_down"], "icon": "mdi:download-network", "icon_color": "cyan"},
            {
                "type": "template",
                "icon": "mdi:printer-3d-nozzle",
                "icon_color": "purple",
                "content": "{{ states('" + E["p1s_progress"] + "') }}%",
            },
        ],
        "card_mod": {"style": f"""
ha-card {{
  --chip-background: rgba(255,255,255,0.08);
  --chip-border-color: rgba(255,120,240,0.45);
  --chip-border-width: 1px;
  --chip-box-shadow: 0 0 10px {PINK}55;
  --chip-height: 40px;
  --chip-font-size: 15px;
  --primary-text-color: {TEXT};
}}
"""},
    }
    return {"type": "grid", "column_span": 3, "cards": [
        {**title, "grid_options": {"columns": "full"}},
        {**chips, "grid_options": {"columns": "full"}},
    ]}


def title_style() -> str:
    return f"""
ha-card {{ background: transparent !important; border: none !important; box-shadow: none !important; }}
.title {{
  background: linear-gradient(90deg, {PINK}, {VIOLET}, {CYAN});
  -webkit-background-clip: text; background-clip: text; color: transparent !important;
  font-size: 34px !important; letter-spacing: .08em; font-weight: 800 !important;
  filter: drop-shadow(0 0 10px {PINK}88);
}}
.subtitle {{ color: {TEXT_DIM} !important; font-size: 16px !important; letter-spacing: .1em; }}
"""


def p1s_card() -> Card:
    remaining_min = "{{ (states('" + E["p1s_remaining"] + "') | float(0) * 60) | round(0) | int }}"
    return glass({
        "type": "custom:mushroom-template-card",
        "entity": E["p1s_status"],
        "primary": "拓竹 P1S · {{ states('" + E["p1s_progress"] + "') }}%",
        "secondary": "剩余 " + remaining_min + " min · 喷嘴 {{ states('" + E["p1s_nozzle"] + "') }}°",
        "icon": "mdi:printer-3d-nozzle",
        "color": "purple",
        "grid_options": {"columns": 12},
    })


# ---------------------------------------------------------------- views


def view(title: str, path: str, icon: str, sections: list[dict[str, Any]], with_header: bool = True) -> dict[str, Any]:
    return {
        "type": "sections",
        "title": title,
        "path": path,
        "icon": icon,
        "max_columns": 3,
        "dense_section_placement": True,
        "background": VIEW_BACKGROUND,
        "sections": ([header_section()] if with_header else []) + sections,
    }


def overview() -> dict[str, Any]:
    return view("总览", "overview", "mdi:view-dashboard-variant", [
        section("CAMERAS", "mdi:cctv", [
            camera("camera.esp32_cam", "ESP32-CAM"),
            camera("camera.tp_link_garden_mainstream", "花园阳台"),
        ]),
        section("CLIMATE", "mdi:snowflake-thermometer", [
            climate("climate.211106234198085_climate", "中央空调"),
            climate("climate.qdhkl_cn_622284516_b23", "松下新风"),
            climate("climate.090615_cn_proxy_585588011_00001_ktf", "客厅空调"),
            glass({
                "type": "custom:mushroom-humidifier-card",
                "entity": "humidifier.dmaker_cn_583154190_22l",
                "name": "除湿机 · 储藏室",
                "show_target_humidity_control": True,
                "collapsible_controls": True,
                "grid_options": {"columns": 12},
            }),
        ]),
        section("LIGHTS", "mdi:lightbulb-group", [
            L("av_track"), L("av_main"), L("av_spot"), L("av_floor"),
            L("av_tvstrip"), L("rd_track"), L("rd_spot"), L("mb_strip"),
        ]),
        section("FABRICATION", "mdi:printer-3d", [
            p1s_card(),
            camera("camera.p1s_01p00a392200797_camera", "P1S 打印仓"),
        ]),
        section("POWER", "mdi:flash", [
            switch("switch.zimi_cn_45531555_v2_on_p_2_1", "影音插排", "mdi:power-socket-eu"),
            switch("switch.zimi_cn_48561052_v2_on_p_2_1", "咖啡插座", "mdi:coffee"),
            switch("switch.lemesh_cn_1085660607_sw0a02_on_p_2_1", "Windows 电脑", "mdi:desktop-tower-monitor"),
            switch("switch.leshi_cn_556443815_v002_on_p_2_1", "iPad 充电", "mdi:tablet"),
        ]),
        section("WATER", "mdi:water", [
            sensor(E["tds"], "出水 TDS", "mdi:water-check"),
            sensor(E["ro_life"], "RO 滤芯", "mdi:filter"),
            glass({
                "type": "custom:mushroom-entity-card",
                "entity": "water_heater.zimi_cn_675844527_h03_s_2_water_heater",
                "name": "小厨宝 · 儿童房",
                "icon": "mdi:water-boiler",
                "icon_color": "pink",
                "grid_options": {"columns": 6},
            }),
            glass({
                "type": "custom:mushroom-entity-card",
                "entity": "water_heater.zimi_cn_695802583_h03_s_2_water_heater",
                "name": "小厨宝 · 主卧",
                "icon": "mdi:water-boiler",
                "icon_color": "pink",
                "grid_options": {"columns": 6},
            }),
        ]),
    ])


def room_views() -> list[dict[str, Any]]:
    return [
        view("影音区", "av", "mdi:theater", [
            section("LIGHTS", "mdi:lightbulb-group", [
                L("av_track"), L("av_main"), L("av_spot"), L("av_floor"), L("av_tvstrip"), L("av_sync"),
                switch("switch.lemesh_cn_1060740227_sw0a01_on_p_2_1", "3D 展示灯", "mdi:cube-outline"),
            ]),
            section("CLIMATE", "mdi:snowflake-thermometer", [
                climate("climate.211106234198085_climate", "中央空调"),
            ]),
            section("MEDIA", "mdi:television-play", [
                media("media_player.homepod_left", "HomePod 左"),
                media("media_player.homepod_right", "HomePod 右"),
                switch("switch.zimi_cn_45531555_v2_on_p_2_1", "影音插排", "mdi:power-socket-eu"),
            ]),
        ], with_header=False),
        view("读书区", "reading", "mdi:book-open-page-variant", [
            section("LIGHTS", "mdi:lightbulb-group", [L("rd_track"), L("rd_spot")]),
            section("SWITCHES", "mdi:light-switch", [
                switch("switch.leshi_cn_556443815_v002_on_p_2_1", "iPad 充电", "mdi:tablet"),
            ]),
        ], with_header=False),
        view("工作区", "workspace", "mdi:desk", [
            section("LIGHTS", "mdi:lightbulb-group", [
                L("wk_well"),
                switch("switch.julun_cn_557791611_jlsw01_on_p_2_1", "屏风灯", "mdi:lamp"),
            ]),
            section("DEVICES", "mdi:desktop-tower-monitor", [
                switch("switch.lemesh_cn_1085660607_sw0a02_on_p_2_1", "Windows 电脑", "mdi:desktop-tower-monitor"),
                switch("switch.giot_cn_1089881395_v6shsm_on_p_2_1", "信号放大器", "mdi:wifi-plus"),
                climate("climate.qdhkl_cn_622284516_b23", "松下新风"),
                media("media_player.xiaomi_cn_330193472_lx04", "小爱触屏音箱"),
            ]),
            section("FABRICATION", "mdi:printer-3d", [
                p1s_card(),
                light("light.p1s_01p00a392200797_chamber_light", "打印仓灯"),
                camera("camera.p1s_01p00a392200797_camera", "P1S 打印仓"),
                camera("camera.esp32_cam", "ESP32-CAM"),
            ]),
        ], with_header=False),
        view("主卧", "master", "mdi:bed-king", [
            section("LIGHTS", "mdi:lightbulb-group", [L("mb_game"), L("mb_strip")]),
            section("MEDIA", "mdi:television", [
                media("media_player.sony_kd_65u8g", "Sony 电视"),
                switch("switch.zimi_cn_48596049_v2_on_p_2_1", "电视插排", "mdi:power-socket-eu"),
            ]),
        ], with_header=False),
        view("客厅", "living", "mdi:sofa", [
            section("CLIMATE", "mdi:snowflake-thermometer", [
                climate("climate.090615_cn_proxy_585588011_00001_ktf", "客厅空调"),
                climate("climate.090615_cn_proxy_585588011_00003_ktf", "VRF 2"),
                climate("climate.090615_cn_proxy_585588011_00004_ktf", "VRF 4"),
                climate("climate.090615_cn_proxy_585588011_00005_ktf", "VRF 5"),
            ]),
            section("MEDIA", "mdi:television", [
                media("media_player.ke_ting_de_xiao_mi_dian_shi_a55", "小米电视 A55"),
                media("media_player.homepod", "HomePod"),
                switch("switch.zimi_cn_48561052_v2_on_p_2_1", "咖啡插座", "mdi:coffee"),
            ]),
        ], with_header=False),
        view("儿童房", "kids", "mdi:teddy-bear", [
            section("ROOM", "mdi:teddy-bear", [
                L("kid_lamp"),
                climate("climate.090615_cn_proxy_585588011_00002_ktf", "儿童房空调"),
                media("media_player.er_tong_fang", "HomePod mini"),
            ]),
        ], with_header=False),
    ]


def build_config() -> dict[str, Any]:
    return {"title": DASHBOARD_TITLE, "views": [overview(), *room_views()]}


# ---------------------------------------------------------------- HA websocket


class HAClient:
    def __init__(self, ws: websockets.ClientConnection) -> None:
        self._ws = ws
        self._next_id = 1

    async def call(self, msg: dict[str, Any]) -> Any:
        msg_id = self._next_id
        self._next_id += 1
        await self._ws.send(json.dumps({"id": msg_id, **msg}))
        while True:
            resp = json.loads(await self._ws.recv())
            if resp.get("id") == msg_id and resp["type"] == "result":
                if not resp["success"]:
                    raise RuntimeError(f"{msg['type']} failed: {resp['error']}")
                return resp["result"]


async def deploy(config: dict[str, Any], token: str) -> None:
    async with websockets.connect(HA_WS, max_size=None) as ws:
        await ws.recv()
        await ws.send(json.dumps({"type": "auth", "access_token": token}))
        auth = json.loads(await ws.recv())
        if auth["type"] != "auth_ok":
            raise RuntimeError(f"HA auth failed: {auth.get('message')}")
        ha = HAClient(ws)

        dashboards = await ha.call({"type": "lovelace/dashboards/list"})
        if not any(d["url_path"] == DASHBOARD_URL_PATH for d in dashboards):
            log.info("creating dashboard %s", DASHBOARD_URL_PATH)
            await ha.call({
                "type": "lovelace/dashboards/create",
                "url_path": DASHBOARD_URL_PATH,
                "title": DASHBOARD_TITLE,
                "icon": "mdi:alien",
                "mode": "storage",
                "show_in_sidebar": True,
                "require_admin": False,
            })
        await ha.call({"type": "lovelace/config/save", "url_path": DASHBOARD_URL_PATH, "config": config})
        log.info("saved %d views to /%s", len(config["views"]), DASHBOARD_URL_PATH)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="print the config JSON instead of pushing it")
    args = parser.parse_args()

    config = build_config()
    if args.dry_run:
        print(json.dumps(config, ensure_ascii=False, indent=2))
        return
    token = os.environ.get("HA_TOKEN")
    if not token:
        raise SystemExit("HA_TOKEN env var is required")
    asyncio.run(deploy(config, token))


if __name__ == "__main__":
    main()
