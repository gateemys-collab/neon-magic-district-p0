"""
Playwright automated verification & real in-game screenshot capture
for Neon Magic District P0.
Uses a single CDP session per page for reliable, fast headless SwiftShader captures.
"""
import os
import json
import base64
import threading
import functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

GAME_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SHOT_DIR = os.path.join(GAME_DIR, "screenshots")
os.makedirs(SHOT_DIR, exist_ok=True)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def start_server():
    handler = functools.partial(QuietHandler, directory=GAME_DIR)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port


def run():
    server, port = start_server()
    url = f"http://127.0.0.1:{port}/index.html"
    errors = []
    report = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=[
                "--use-gl=angle",
                "--use-angle=swiftshader",
                "--enable-unsafe-swiftshader",
                "--ignore-gpu-blocklist",
            ],
        )

        # 1. Desktop 1280x720 High Quality Verification & Shots
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.on("pageerror", lambda err: errors.append(f"PAGEERROR: {err}"))
        page.on("console", lambda msg: errors.append(f"CONSOLE {msg.type}: {msg.text}") if msg.type == "error" else None)

        page.goto(url)
        page.wait_for_timeout(2400)

        # Measure live software-WebGL stats before pausing for deterministic shots
        report["high_live"] = page.evaluate("() => window.__NEON_DISTRICT__.getStats()")
        page.evaluate("() => window.__NEON_DISTRICT__.setPaused(true)")
        cdp = page.context.new_cdp_session(page)

        def step_n(n, dt=0.05):
            page.evaluate(f"() => {{ for (let i=0; i<{n}; i++) window.__NEON_DISTRICT__.stepFrame({dt}, i === {n} - 1); }}")

        def snap(cdp_sess, filename):
            res = cdp_sess.send("Page.captureScreenshot", {"format": "png"})
            with open(os.path.join(SHOT_DIR, filename), "wb") as f:
                f.write(base64.b64decode(res["data"]))
            print(f"[shot] {filename}", flush=True)

        # Shot 1: Main Street Walk View (Third-Person Follow, Hero Corner & Sky Fish)
        page.evaluate("() => { window.__NEON_DISTRICT__.setCameraMode('third'); window.__NEON_DISTRICT__.teleport(0, 0, 13.5, Math.PI); window.__NEON_DISTRICT__.setCameraAngles({ yaw: 0.08, pitch: 0.22, dist: 7.5 }); }")
        step_n(2, 0.033)
        snap(cdp, "01_main_street_walk.png")
        report["high_street"] = page.evaluate("() => window.__NEON_DISTRICT__.getStats()")

        # Shot 2: Oblique Isometric Overview (District layout, height layers, Plaza, Ribbon)
        page.evaluate("() => { window.__NEON_DISTRICT__.setCameraMode('oblique'); window.__NEON_DISTRICT__.teleport(1.0, 0, -2.0, Math.PI); window.__NEON_DISTRICT__.setCameraAngles({ yaw: 0.62, pitch: 0.72, dist: 25.5 }); }")
        step_n(2, 0.033)
        snap(cdp, "02_oblique_overview.png")
        report["high_oblique"] = page.evaluate("() => window.__NEON_DISTRICT__.getStats()")

        # Shot 3: Hero Corner Building & Plaza Bounce Flower Close-up
        page.evaluate("() => { window.__NEON_DISTRICT__.setCameraMode('third'); window.__NEON_DISTRICT__.teleport(2.0, 0, -3.5, -Math.PI * 0.65); window.__NEON_DISTRICT__.setCameraAngles({ yaw: 0.52, pitch: 0.22, dist: 7.2 }); }")
        step_n(2, 0.033)
        snap(cdp, "03_plaza_flower_hero_corner.png")

        # Shot 3b: Architectural Facade Close-Up (Warm Mist Cafe striped awning, shutters, mansard roof & Boutique pilasters)
        page.evaluate("() => { window.__NEON_DISTRICT__.setCameraMode('third'); window.__NEON_DISTRICT__.teleport(-1.2, 0, 14.5, Math.PI * 0.5); window.__NEON_DISTRICT__.setCameraAngles({ yaw: -1.18, pitch: 0.14, dist: 6.2 }); }")
        step_n(2, 0.033)
        snap(cdp, "03b_facade_closeup.png")

        # Test Magic 1: Trigger Bounce Flower -> Mid-flight shot -> Verify landing on 2F Walkway (Y ≈ 4.2)
        page.evaluate("() => { window.__NEON_DISTRICT__.teleport(1.5, 0, -4.6, Math.PI); window.__NEON_DISTRICT__.setCameraAngles({ yaw: 0.25, pitch: 0.24, dist: 8.2 }); }")
        step_n(2, 0.033)
        before_bounce = page.evaluate("() => window.__NEON_DISTRICT__.getStats()")
        page.evaluate("() => window.__NEON_DISTRICT__.interact()")
        step_n(18, 0.05)  # 0.90s into charge + parabolic flight
        snap(cdp, "04_bounce_flower_flight.png")
        step_n(25, 0.05)  # Complete flight & land on 2F Walkway
        after_bounce = page.evaluate("() => window.__NEON_DISTRICT__.getStats()")
        report["magic_bounce_flower"] = {"before": before_bounce, "after": after_bounce}

        # Test Magic 2: Walk onto Luminous Ribbon Bridge (Y ≈ 5.1)
        page.evaluate("() => { window.__NEON_DISTRICT__.setCameraMode('third'); window.__NEON_DISTRICT__.teleport(-0.5, 5.2, -8.5, Math.PI / 2); window.__NEON_DISTRICT__.setCameraAngles({ yaw: -1.15, pitch: 0.25, dist: 7.5 }); }")
        step_n(3, 0.033)
        snap(cdp, "05_luminous_ribbon_bridge.png")
        report["magic_ribbon"] = page.evaluate("() => window.__NEON_DISTRICT__.getStats()")

        # Shot 6: Rooftop Terrace Overlook (Y = 8.24 looking North-West across Main Street & Distant Spire)
        page.evaluate("() => { window.__NEON_DISTRICT__.setCameraMode('third'); window.__NEON_DISTRICT__.teleport(9.2, 8.24, 5.2, -Math.PI * 0.72); window.__NEON_DISTRICT__.setCameraAngles({ yaw: 0.72, pitch: 0.16, dist: 6.8 }); }")
        step_n(2, 0.033)
        snap(cdp, "06_rooftop_overlook.png")
        report["rooftop_zone"] = page.evaluate("() => window.__NEON_DISTRICT__.getStats()")

        # Test Magic 3: Board Sky Neon Fish at Ground Dock & Ride over Main Street
        page.evaluate("() => { window.__NEON_DISTRICT__.dockFishAtStation(0); window.__NEON_DISTRICT__.teleport(4.6, 0, 7.5, -Math.PI / 2); }")
        step_n(2, 0.033)
        fish_prompt = page.evaluate("() => window.__NEON_DISTRICT__.getStats()")
        page.evaluate("() => window.__NEON_DISTRICT__.interact()")
        step_n(125, 0.05)  # Depart dock and glide gracefully above Main Street & Plaza
        page.evaluate("() => { window.__NEON_DISTRICT__.setCameraAngles({ yaw: 0.45, pitch: 0.22, dist: 8.5 }); }")
        step_n(2, 0.033)
        snap(cdp, "07_sky_fish_riding.png")
        fish_riding = page.evaluate("() => window.__NEON_DISTRICT__.getStats()")
        report["magic_sky_fish"] = {"prompt_at_dock": fish_prompt, "while_riding": fish_riding}

        # Test Low Quality Tier Metrics
        page.evaluate("() => { window.__NEON_DISTRICT__.setQuality('low'); window.__NEON_DISTRICT__.teleport(0, 0, 13.5, Math.PI); }")
        step_n(2, 0.033)
        report["low_quality_street"] = page.evaluate("() => window.__NEON_DISTRICT__.getStats()")

        cdp.detach()
        page.close()

        # 2. Mobile Portrait Viewport Check (390x844)
        mob = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        mob.goto(url + "?q=low")
        mob.wait_for_timeout(2000)
        mob.evaluate("() => { window.__NEON_DISTRICT__.setPaused(true); window.__NEON_DISTRICT__.stepFrame(0.033); }")
        mob_cdp = mob.context.new_cdp_session(mob)
        snap(mob_cdp, "08_mobile_portrait.png")
        report["mobile_low"] = mob.evaluate("() => window.__NEON_DISTRICT__.getStats()")
        mob_cdp.detach()
        mob.close()

        browser.close()

    server.shutdown()
    report["errors"] = errors
    out_json = os.path.join(SHOT_DIR, "verify_report.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(json.dumps(report, indent=2, ensure_ascii=False), flush=True)
    if errors:
        raise SystemExit(f"Found {len(errors)} runtime errors!")


if __name__ == "__main__":
    run()
