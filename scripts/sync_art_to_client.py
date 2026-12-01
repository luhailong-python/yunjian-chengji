import datetime
import json
import os
import pathlib
import shutil
import sys

WORKSPACE = pathlib.Path(__file__).resolve().parent.parent
ART_CANDIDATES = [WORKSPACE / "art"]
if os.environ.get("YUNJIAN_ART_ROOT"):
    ART_CANDIDATES.append(pathlib.Path(os.environ["YUNJIAN_ART_ROOT"]))
CLIENT_RES_ROOT = WORKSPACE / "client" / "Assets" / "Resources"
ART_OUT_ROOT = CLIENT_RES_ROOT / "YunjianArt"
CATALOG_OUT = CLIENT_RES_ROOT / "Yunjian" / "art-catalog.json"


def find_art_root():
    for cand in ART_CANDIDATES:
        if (cand / "assets" / "art-pack-manifest.json").is_file():
            return cand.resolve()
    raise RuntimeError(f"Could not find art-pack-manifest.json in {ART_CANDIDATES}")


def copy_asset(src_file: pathlib.Path, rel_res_path_no_ext: str):
    ext = src_file.suffix.lower()
    dst = CLIENT_RES_ROOT / (rel_res_path_no_ext + ext)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists() or dst.stat().st_size != src_file.stat().st_size:
        shutil.copy2(src_file, dst)
    return rel_res_path_no_ext.replace("\\", "/")


def pick_tier_output(outputs, tier="medium"):
    if not isinstance(outputs, list):
        return None
    for preferred in (tier, "medium", "large", "small"):
        for o in outputs:
            if not isinstance(o, dict):
                continue
            sc = o.get("scale") or o.get("view")
            if sc == preferred and o.get("file"):
                return o
    return outputs[0] if outputs and isinstance(outputs[0], dict) else None


def compute_pivot_from_output(out_obj, default_px=0.5, default_py=0.25):
    if not isinstance(out_obj, dict):
        return default_px, default_py
    p = out_obj.get("pivotUnityBottomLeftUV") or out_obj.get("unityPivotBottomLeftUV")
    if isinstance(p, list) and len(p) == 2:
        return float(p[0]), float(p[1])
    anchor = out_obj.get("anchorTopLeftXY")
    size = out_obj.get("size") or out_obj.get("canvas")
    if isinstance(anchor, list) and len(anchor) == 2 and isinstance(size, list) and len(size) == 2 and size[0] > 0 and size[1] > 0:
        px = float(anchor[0]) / float(size[0])
        py = 1.0 - (float(anchor[1]) / float(size[1]))
        return round(px, 5), round(py, 5)
    return default_px, default_py


def ppu_for_tier(tier, out_obj=None):
    if isinstance(out_obj, dict) and out_obj.get("pixelsPerUnit"):
        return float(out_obj["pixelsPerUnit"])
    if tier == "large":
        return 256.0
    if tier == "small":
        return 64.0
    return 128.0


def main():
    tier = sys.argv[1] if len(sys.argv) > 1 else "medium"
    art_root = find_art_root()
    print(f"[sync_art] Source art root : {art_root}")
    print(f"[sync_art] Target client   : {ART_OUT_ROOT}")
    print(f"[sync_art] Scale tier      : {tier}")

    world_entries = []
    seen_world = set()
    ui_entries = []
    seen_ui = set()

    def add_world(entry):
        aid = entry["assetId"]
        if aid not in seen_world:
            world_entries.append(entry)
            seen_world.add(aid)

    def add_ui(entry):
        uid = entry["id"]
        if uid not in seen_ui:
            ui_entries.append(entry)
            seen_ui.add(uid)

    # 1. Standing buildings & nature (151 items)
    st = json.loads((art_root / "assets/world/standing/manifest.json").read_text(encoding="utf-8"))
    for a in st.get("assets", []):
        aid = a.get("assetId")
        if not aid or aid in seen_world:
            continue
        out = pick_tier_output(a.get("outputs", []), tier)
        if not out or not out.get("file"):
            continue
        src = art_root / out["file"].replace("\\", "/")
        if not src.is_file():
            continue
        res_path = copy_asset(src, f"YunjianArt/world/standing/{aid}")
        px, py = compute_pivot_from_output(out, 0.5, 0.25)
        fp = a.get("footprint") or [1, 1]
        add_world({
            "assetId": aid,
            "sourceName": a.get("sourceName", aid),
            "displayNameZh": a.get("sourceName", aid),
            "family": a.get("family", "standing"),
            "category": "standing",
            "footprintW": int(fp[0]) if len(fp) >= 2 else 1,
            "footprintH": int(fp[1]) if len(fp) >= 2 else 1,
            "buildCost": 100 * max(1, int(fp[0]) * int(fp[1])),
            "pivotX": px,
            "pivotY": py,
            "pixelsPerUnit": ppu_for_tier(tier, out),
            "resourcePath": res_path,
            "sourceFile": out["file"],
        })

    # 2. Infrastructure, terrain & underground pipes/subways (139 items)
    inf = json.loads((art_root / "assets/world/infrastructure-final/manifest.json").read_text(encoding="utf-8"))
    for a in inf.get("assets", []):
        aid = a.get("assetId")
        if not aid or aid in seen_world:
            continue
        out = pick_tier_output(a.get("outputs", []), tier)
        rel_file = out.get("file") if out else a.get("preferredFile")
        if not rel_file:
            continue
        src = art_root / rel_file.replace("\\", "/")
        if not src.is_file():
            continue
        res_path = copy_asset(src, f"YunjianArt/world/infra/{aid}")
        px, py = compute_pivot_from_output(out, 0.5, 0.5)
        fp = a.get("sourceFootprint") or [1, 1]
        add_world({
            "assetId": aid,
            "sourceName": a.get("sourceName", aid),
            "displayNameZh": a.get("sourceName", aid),
            "family": a.get("family", "infrastructure"),
            "category": "infrastructure",
            "footprintW": int(fp[0]) if len(fp) >= 2 else 1,
            "footprintH": int(fp[1]) if len(fp) >= 2 else 1,
            "buildCost": 40,
            "pivotX": px,
            "pivotY": py,
            "pixelsPerUnit": ppu_for_tier(tier, out),
            "resourcePath": res_path,
            "sourceFile": rel_file,
        })

    # 3. Bridges, tunnels & highways (39 items)
    net = json.loads((art_root / "assets/world/networks/final-33-35/manifest.json").read_text(encoding="utf-8"))
    for key in ("assets", "variants"):
        for a in net.get(key, []):
            aid = a.get("assetId")
            if not aid or aid in seen_world:
                continue
            rel_file = None
            out = pick_tier_output(a.get("outputs", []), tier)
            if out and out.get("file"):
                rel_file = out["file"]
            elif isinstance(a.get("scaleOutputs"), dict) and tier in a["scaleOutputs"]:
                so = a["scaleOutputs"][tier]
                if isinstance(so, dict) and so.get("file"):
                    rel_file = so["file"]
                    out = so
            if not rel_file:
                rel_file = a.get("preferredFile") or a.get("file")
            if not rel_file:
                continue
            src = art_root / rel_file.replace("\\", "/")
            if not src.is_file():
                continue
            res_path = copy_asset(src, f"YunjianArt/world/bridges/{aid}")
            px, py = compute_pivot_from_output(out, 0.5, 0.3125)
            fp = a.get("footprint") or [1, 1]
            add_world({
                "assetId": aid,
                "sourceName": a.get("sourceAssetId", aid),
                "displayNameZh": aid,
                "family": "bridges-tunnels",
                "category": "bridges",
                "footprintW": int(fp[0]) if len(fp) >= 2 else 1,
                "footprintH": int(fp[1]) if len(fp) >= 2 else 1,
                "buildCost": 200,
                "pivotX": px,
                "pivotY": py,
                "pixelsPerUnit": ppu_for_tier(tier, out),
                "resourcePath": res_path,
                "sourceFile": rel_file,
            })

    # 4. Zone ground surfaces (9 zones + xund-21) — prefer 256px medium match (PPU=128)
    zs = json.loads((art_root / "assets/world/underground/surfaces-32/manifest.json").read_text(encoding="utf-8"))
    for a in zs.get("assets", []):
        aid = a.get("assetId")
        if not aid:
            continue
        chosen = None
        for o in a.get("outputs", []):
            fn = o.get("file", "")
            if "-256." in fn:
                chosen = fn
                break
        if not chosen and a.get("outputs"):
            chosen = a["outputs"][0].get("file")
        if not chosen:
            continue
        src = art_root / chosen.replace("\\", "/")
        if not src.is_file():
            continue
        ppu = 128.0 if "-256." in chosen else 256.0
        res_path = copy_asset(src, f"YunjianArt/world/zones/{aid}")
        add_world({
            "assetId": aid,
            "sourceName": aid,
            "displayNameZh": aid,
            "family": "zone-surface",
            "category": "auxiliary",
            "footprintW": 1, "footprintH": 1, "buildCost": 25,
            "pivotX": 0.5, "pivotY": 0.5, "pixelsPerUnit": ppu,
            "resourcePath": res_path,
            "sourceFile": chosen,
        })

    # 5. Unpowered marker 386 + Served water ground 467 + Water flow animation frames (00..05)
    pm = json.loads((art_root / "assets/world/power-markers/manifest.json").read_text(encoding="utf-8"))
    pm_out = pick_tier_output(pm.get("outputs", []), tier)
    if pm_out and pm_out.get("file"):
        src = art_root / pm_out["file"].replace("\\", "/")
        if src.is_file():
            res_path = copy_asset(src, "YunjianArt/world/aux/unpowered-386")
            px, py = compute_pivot_from_output(pm_out, 0.5, 0.5)
            add_world({
                "assetId": "unpowered-386",
                "sourceName": "UNPOWERED_MARKER_386",
                "displayNameZh": "断电告警",
                "family": "auxiliary",
                "category": "auxiliary",
                "footprintW": 1, "footprintH": 1, "buildCost": 0,
                "pivotX": px, "pivotY": py, "pixelsPerUnit": 128.0,
                "resourcePath": res_path,
                "sourceFile": pm_out["file"],
            })

    stf = json.loads((art_root / "assets/world/underground/states-final/manifest.json").read_text(encoding="utf-8"))
    sg = stf.get("servedGround", {})
    if isinstance(sg, dict) and sg.get("file"):
        src = art_root / sg["file"].replace("\\", "/")
        if src.is_file():
            res_path = copy_asset(src, "YunjianArt/world/aux/served-ground467")
            add_world({
                "assetId": "served-ground467",
                "sourceName": "SERVED_WATER_GROUND_467",
                "displayNameZh": "供水覆盖",
                "family": "auxiliary",
                "category": "auxiliary",
                "footprintW": 1, "footprintH": 1, "buildCost": 0,
                "pivotX": 0.5, "pivotY": 0.5, "pixelsPerUnit": 256.0,
                "resourcePath": res_path,
                "sourceFile": sg["file"],
            })

    wf = json.loads((art_root / "assets/world/terrain/flow-final/manifest.json").read_text(encoding="utf-8"))
    for idx, fr in enumerate(wf.get("sharedWaterFrames", {}).get("frames", [])[:6]):
        rel = fr.get("file") if isinstance(fr, dict) else (fr if isinstance(fr, str) else "")
        if not rel:
            continue
        src = art_root / rel.replace("\\", "/")
        if src.is_file():
            aid = f"water-flow-{idx:02d}"
            res_path = copy_asset(src, f"YunjianArt/world/water/{aid}")
            add_world({
                "assetId": aid,
                "sourceName": aid,
                "displayNameZh": "水流帧",
                "family": "water-flow",
                "category": "auxiliary",
                "footprintW": 1, "footprintH": 1, "buildCost": 0,
                "pivotX": 0.5, "pivotY": 0.5, "pixelsPerUnit": 256.0,
                "resourcePath": res_path,
                "sourceFile": rel,
            })

    # 6. Dynamic motion / disaster / vehicle medium sprites (fire, smoke, tornado, explosion, dispatch, cars)
    mot = json.loads((art_root / "assets/world/motion/manifest.json").read_text(encoding="utf-8"))
    wanted_motion = {"fx-fire", "fx-smoke", "fx-tornado", "fx-explosion", "vehicle-dispatch", "vehicle-cars"}
    for fam in mot.get("families", []):
        fname = fam.get("family", "")
        if fname not in wanted_motion:
            continue
        for fidx, fr in enumerate(fam.get("frames", [])):
            tinfo = fr.get("tiers", {}).get("medium") or fr.get("tiers", {}).get("large")
            if not isinstance(tinfo, dict) or not tinfo.get("file"):
                continue
            src = art_root / tinfo["file"].replace("\\", "/")
            if not src.is_file():
                continue
            aid = f"{fname}-{fidx:02d}"
            res_path = copy_asset(src, f"YunjianArt/world/motion/{aid}")
            add_world({
                "assetId": aid,
                "sourceName": aid,
                "displayNameZh": aid,
                "family": fname,
                "category": "motion",
                "footprintW": 1, "footprintH": 1, "buildCost": 0,
                "pivotX": 0.5, "pivotY": 0.25, "pixelsPerUnit": 128.0,
                "resourcePath": res_path,
                "sourceFile": tinfo["file"],
            })

    # 7. Common UI controls (51 items with exact 9-slice borders)
    cm = json.loads((art_root / "assets/common-manifest.json").read_text(encoding="utf-8"))
    for a in cm.get("assets", []):
        uid = a.get("id")
        rel_file = a.get("file")
        if not uid or not rel_file:
            continue
        src = art_root / rel_file.replace("\\", "/")
        if not src.is_file():
            continue
        res_path = copy_asset(src, f"YunjianArt/ui/common/{uid}")
        b = a.get("borderLeftBottomRightTop") or [0, 0, 0, 0]
        piv = a.get("pivot") or [0.5, 0.5]
        add_ui({
            "id": uid,
            "category": "common",
            "width": int(a.get("width", 0)),
            "height": int(a.get("height", 0)),
            "borderL": int(b[0]) if len(b) == 4 else 0,
            "borderB": int(b[1]) if len(b) == 4 else 0,
            "borderR": int(b[2]) if len(b) == 4 else 0,
            "borderT": int(b[3]) if len(b) == 4 else 0,
            "pivotX": float(piv[0]) if len(piv) == 2 else 0.5,
            "pivotY": float(piv[1]) if len(piv) == 2 else 0.5,
            "resourcePath": res_path,
            "sourceFile": rel_file,
        })

    # 8. 32 Toolbar Icons
    ic = json.loads((art_root / "assets/icons-manifest.json").read_text(encoding="utf-8"))
    for a in ic.get("icons", []):
        uid = a.get("id")
        rel_file = a.get("file")
        if not uid or not rel_file:
            continue
        src = art_root / rel_file.replace("\\", "/")
        if not src.is_file():
            continue
        res_path = copy_asset(src, f"YunjianArt/ui/icons/{uid}")
        add_ui({
            "id": uid,
            "category": "icon",
            "width": int(a.get("width", 384)),
            "height": int(a.get("height", 384)),
            "borderL": 0, "borderB": 0, "borderR": 0, "borderT": 0,
            "pivotX": 0.5, "pivotY": 0.5,
            "resourcePath": res_path,
            "sourceFile": rel_file,
        })

    # 9. Overlays
    ov = json.loads((art_root / "assets/overlays-manifest.json").read_text(encoding="utf-8"))
    for a in ov.get("assets", []):
        uid = a.get("id")
        rel_file = a.get("file")
        if not uid or not rel_file:
            continue
        src = art_root / rel_file.replace("\\", "/")
        if not src.is_file():
            continue
        res_path = copy_asset(src, f"YunjianArt/ui/overlays/{uid}")
        add_ui({
            "id": uid,
            "category": "overlay",
            "width": int(a.get("width", 256)),
            "height": int(a.get("height", 128)),
            "borderL": 0, "borderB": 0, "borderR": 0, "borderT": 0,
            "pivotX": 0.5, "pivotY": 0.5,
            "resourcePath": res_path,
            "sourceFile": rel_file,
        })

    # 10. Backgrounds, Branding Logo & News Illustrations
    for bg_file in sorted((art_root / "assets/backgrounds").glob("*.png")):
        uid = bg_file.stem
        res_path = copy_asset(bg_file, f"YunjianArt/ui/backgrounds/{uid}")
        add_ui({
            "id": uid,
            "category": "background",
            "width": 1672, "height": 941,
            "borderL": 0, "borderB": 0, "borderR": 0, "borderT": 0,
            "pivotX": 0.5, "pivotY": 0.5,
            "resourcePath": res_path,
            "sourceFile": str(bg_file.relative_to(art_root)).replace("\\", "/"),
        })

    br = json.loads((art_root / "assets/branding/yunjian-chengji/manifest.json").read_text(encoding="utf-8"))
    for a in br.get("exports", []):
        uid = a.get("assetId")
        rel_file = a.get("file")
        if not uid or not rel_file:
            continue
        src = art_root / rel_file.replace("\\", "/")
        if not src.is_file():
            continue
        res_path = copy_asset(src, f"YunjianArt/ui/branding/{uid}")
        add_ui({
            "id": uid,
            "category": "branding",
            "width": int(a.get("width", 1024)),
            "height": int(a.get("height", 448)),
            "borderL": 0, "borderB": 0, "borderR": 0, "borderT": 0,
            "pivotX": 0.5, "pivotY": 0.5,
            "resourcePath": res_path,
            "sourceFile": rel_file,
        })

    # News & Event Illustrations (15 unique 390px illustrations)
    npp = json.loads((art_root / "assets/illustrations/news-picture-policy.json").read_text(encoding="utf-8"))
    for r in npp.get("newsStoryRoutes", []):
        uid = r.get("assetId")
        rel_file = r.get("file")
        if not uid or not rel_file or uid in seen_ui:
            continue
        src = art_root / rel_file.replace("\\", "/")
        if not src.is_file():
            continue
        res_path = copy_asset(src, f"YunjianArt/ui/illustrations/{uid}")
        add_ui({
            "id": uid,
            "category": "illustration",
            "width": 390, "height": 260,
            "borderL": 0, "borderB": 0, "borderR": 0, "borderT": 0,
            "pivotX": 0.5, "pivotY": 0.5,
            "resourcePath": res_path,
            "sourceFile": rel_file,
        })

    # 11. Multiplayer & Defense UI + Enemy frames (44 assets from assets/multiplayer-defense/manifest.json)
    mp_manifest = art_root / "assets" / "multiplayer-defense" / "manifest.json"
    if mp_manifest.is_file():
        mp = json.loads(mp_manifest.read_text(encoding="utf-8"))
        for w in mp.get("worldAssets", []):
            aid = w.get("assetId")
            rel_file = w.get("file")
            if not aid or not rel_file:
                continue
            src = art_root / rel_file.replace("\\", "/")
            if not src.is_file():
                continue
            piv = w.get("pivot") or [0.5, 0.08]
            res_path = copy_asset(src, f"YunjianArt/world/defense/{aid}")
            add_world({
                "assetId": aid,
                "sourceName": aid,
                "displayNameZh": aid,
                "family": w.get("family", "defense-enemy"),
                "category": w.get("category", "defense-enemy"),
                "footprintW": 1, "footprintH": 1, "buildCost": 0,
                "pivotX": float(piv[0]), "pivotY": float(piv[1]),
                "pixelsPerUnit": float(w.get("pixelsPerUnit", 128.0)),
                "resourcePath": res_path,
                "sourceFile": rel_file,
            })
        for u in mp.get("uiAssets", []):
            uid = u.get("id")
            rel_file = u.get("file")
            if not uid or not rel_file:
                continue
            src = art_root / rel_file.replace("\\", "/")
            if not src.is_file():
                continue
            b = u.get("borderLeftBottomRightTop") or [0, 0, 0, 0]
            piv = u.get("pivot") or [0.5, 0.5]
            sub_cat = u.get("category", "mp-ui")
            res_path = copy_asset(src, f"YunjianArt/ui/{sub_cat}/{uid}")
            add_ui({
                "id": uid,
                "category": sub_cat,
                "width": int(u.get("width", 384)),
                "height": int(u.get("height", 384)),
                "borderL": int(b[0]) if len(b) == 4 else 0,
                "borderB": int(b[1]) if len(b) == 4 else 0,
                "borderR": int(b[2]) if len(b) == 4 else 0,
                "borderT": int(b[3]) if len(b) == 4 else 0,
                "pivotX": float(piv[0]) if len(piv) == 2 else 0.5,
                "pivotY": float(piv[1]) if len(piv) == 2 else 0.5,
                "resourcePath": res_path,
                "sourceFile": rel_file,
            })

    # 12. Spring Festival Taoist Q-version UI theme pack (13 PNGs in designs/yunjian-spring-festival-ui/)
    sf_root = art_root / "designs" / "yunjian-spring-festival-ui"
    if sf_root.is_dir():
        sf_specs = [
            ("spring_login_bg",               "backgrounds/spring_login_bg.png",               "spring-bg",      1920, 1080, [0, 0, 0, 0]),
            ("spring_world_map_bg",           "backgrounds/spring_world_map_bg.png",           "spring-bg",      1920, 1080, [0, 0, 0, 0]),
            ("spring_panel_main",             "panels/spring_panel_main.png",                  "spring-panel",   1546,  743, [97, 74, 97, 99]),
            ("spring_top_bar",                "panels/spring_top_bar.png",                     "spring-panel",   1920,   96, [80, 0, 80, 0]),
            ("spring_bottom_bar",             "panels/spring_bottom_bar.png",                  "spring-panel",   1920,  160, [80, 0, 80, 0]),
            ("spring_btn_primary_normal",     "buttons/spring_btn_primary_normal.png",         "spring-button",   360,   96, [32, 0, 32, 0]),
            ("spring_btn_primary_pressed",    "buttons/spring_btn_primary_pressed.png",        "spring-button",   360,   96, [32, 0, 32, 0]),
            ("spring_btn_secondary_normal",   "buttons/spring_btn_secondary_normal.png",       "spring-button",   360,   96, [32, 0, 32, 0]),
            ("spring_btn_secondary_pressed",  "buttons/spring_btn_secondary_pressed.png",      "spring-button",   360,   96, [32, 0, 32, 0]),
            ("spring_treasury_badge",         "festive/spring_treasury_badge.png",             "spring-festive",  256,  256, [0, 0, 0, 0]),
            ("spring_avatar_frame",           "festive/spring_avatar_frame.png",               "spring-festive",  384,  384, [0, 0, 0, 0]),
            ("spring_news_header",            "festive/spring_news_header.png",                "spring-festive",  960,  140, [0, 0, 0, 0]),
            ("spring_defense_victory_banner", "festive/spring_defense_victory_banner.png",     "spring-festive",  960,  240, [0, 0, 0, 0]),
        ]
        for uid, rel_sub, sub_cat, w, h, b in sf_specs:
            src = sf_root / rel_sub
            if not src.is_file():
                continue
            res_path = copy_asset(src, f"YunjianArt/ui/spring/{uid}")
            add_ui({
                "id": uid,
                "category": sub_cat,
                "width": w,
                "height": h,
                "borderL": b[0], "borderB": b[1], "borderR": b[2], "borderT": b[3],
                "pivotX": 0.5, "pivotY": 0.5,
                "resourcePath": res_path,
                "sourceFile": f"designs/yunjian-spring-festival-ui/{rel_sub}",
            })

    # 13. Primary Chinese UI font (NotoSansSC-VF.ttf + OFL license)
    for fn in ("NotoSansSC-VF.ttf", "Sans-OFL.txt"):
        src = art_root / "assets" / "fonts" / fn
        if src.is_file():
            dst = ART_OUT_ROOT / "fonts" / fn
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists() or dst.stat().st_size != src.stat().st_size:
                shutil.copy2(src, dst)

    CATALOG_OUT.parent.mkdir(parents=True, exist_ok=True)
    catalog = {
        "gameName": "云间城记",
        "tier": tier,
        "generatedAtUtc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "worldAssets": world_entries,
        "uiAssets": ui_entries,
    }
    CATALOG_OUT.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")

    total_bytes = sum(f.stat().st_size for f in ART_OUT_ROOT.rglob("*") if f.is_file())
    print(f"[sync_art] DONE: {len(world_entries)} world/aux/motion assets + {len(ui_entries)} UI/illustration assets synced ({total_bytes/1024/1024:.1f} MB)")
    print(f"[sync_art] Catalog written to {CATALOG_OUT}")


if __name__ == "__main__":
    main()
