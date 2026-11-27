"""
ENTIU GLOBAL 4.0 — REFERENCE COLLECTION BATCH 1 BUILDER
Builds 3 completely independent, structurally distinct, 6-page business templates:
  1. ENTIU-AUTO-001   (Automotive Motorsport Performance — Dark Precision)
  2. ENTIU-GASTRO-001 (Fine Dining Restaurant — Warm Editorial Magazine)
  3. ENTIU-BUILD-001  (Architectural Construction — Stark Swiss Grid)
Zero reused photography (24 unique images, 8 per template). Zero Lorem Ipsum.
Honest demo brand disclaimers. Full manifest.json + README.md + reference-gallery.html.
"""
import os
import json

ROOT = r"C:\Users\Agatka\.gemini\antigravity\scratch\uk-previews"
V4_DIR = os.path.join(ROOT, "templates", "v4")

# 24 strictly unique Unsplash photo IDs (8 per template, ZERO overlap with each other!)
PHOTOS = {
    "ENTIU-AUTO-001": [
        "https://images.unsplash.com/photo-1503376780353-7e6692767b70?auto=format&fit=crop&w=1400&q=85",
        "https://images.unsplash.com/photo-1486262715619-67b85e0b08d3?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1530046339160-ce3e530c7d2f?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1517524008697-84bbe3c3fd98?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1542362567-b07e54358753?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1507136566006-cfc505b114fc?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1552519507-da3b142c6e3d?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1494976388531-d1058494cdd8?auto=format&fit=crop&w=1200&q=80",
    ],
    "ENTIU-GASTRO-001": [
        "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?auto=format&fit=crop&w=1400&q=85",
        "https://images.unsplash.com/photo-1559339352-11d035aa65de?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1544025162-d76694265947?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1510812431401-41d2bd2722f3?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1550966871-3ed3cdb5ed0c?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1470337458703-46ad1756a187?auto=format&fit=crop&w=1200&q=80",
    ],
    "ENTIU-BUILD-001": [
        "https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=1400&q=85",
        "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1503387762-592deb58ef4e?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1512917774080-9991f1c4c750?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1600566753376-12c8ab7fb75b?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1541888946425-d81bb19240f5?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1600585154526-990dced4db0d?auto=format&fit=crop&w=1200&q=80",
        "https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=1200&q=80",
    ],
}

def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")

# ==============================================================================
# 1. ENTIU-AUTO-001 — Korsak Performance Garage (Dark Motorsport Precision)
# ==============================================================================
def build_auto():
    tid = "ENTIU-AUTO-001"
    d = os.path.join(V4_DIR, tid)
    ph = PHOTOS[tid]
    nav = [
        ("index.html", "Overview"),
        ("about.html", "Workshop"),
        ("services.html", "Services"),
        ("diagnostics.html", "Diagnostics"),
        ("pricing.html", "Pricing"),
        ("booking.html", "Book Bay"),
    ]
    def shell(active, title, desc, body):
        links = "".join(
            f'<a href="{h}" class="{"text-white border-b-2 border-rose-500 pb-1" if h==active else "text-zinc-400 hover:text-white"} transition">{lbl}</a>'
            for h, lbl in nav
        )
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title} — Korsak Performance (ENTIU Demo)</title>
  <meta name="description" content="{desc}" />
  <meta name="robots" content="noindex, nofollow" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&family=Syne:wght@700;800&display=swap" rel="stylesheet" />
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    body {{ background:#090a0d; color:#f4f4f5; font-family:'Inter',sans-serif; }}
    .f-disp {{ font-family:'Syne',sans-serif; }}
    .f-mono {{ font-family:'JetBrains Mono',monospace; }}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation:none!important; transition:none!important; }} }}
  </style>
</head>
<body class="min-h-screen flex flex-col">
  <div class="bg-rose-600/15 border-b border-rose-500/30 px-4 py-1.5 text-center text-[11px] font-medium text-rose-200">
    ENTIU 4.0 Reference Demo (`{tid}`) — Illustrative brand &amp; sample pricing. Replace with your workshop details.
  </div>
  <header class="sticky top-0 z-40 border-b border-white/10 bg-[#090a0d]/90 backdrop-blur-xl">
    <div class="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
      <a href="index.html" class="flex items-center gap-3">
        <span class="flex h-8 w-8 items-center justify-center bg-rose-600 f-disp text-sm font-extrabold text-white">K</span>
        <span class="f-disp text-base font-extrabold tracking-tight text-white">KORSAK<span class="text-rose-500">.AUTO</span></span>
      </a>
      <nav class="hidden md:flex items-center gap-7 text-xs font-semibold uppercase tracking-wider">{links}</nav>
      <a href="booking.html" class="bg-rose-600 px-4 py-2 text-xs font-bold uppercase tracking-wider text-white hover:bg-rose-500 transition">Reserve Bay →</a>
    </div>
    <nav class="flex md:hidden gap-4 overflow-x-auto border-t border-white/10 px-6 py-2.5 text-[11px] font-semibold uppercase tracking-wider">{links}</nav>
  </header>
  <main class="flex-1">{body}</main>
  <footer class="border-t border-white/10 bg-[#050608] py-12 text-xs text-zinc-400">
    <div class="mx-auto grid max-w-7xl gap-8 px-6 md:grid-cols-4">
      <div>
        <div class="f-disp text-base font-extrabold text-white">KORSAK<span class="text-rose-500">.AUTO</span></div>
        <p class="mt-2 leading-relaxed">Independent performance &amp; European vehicle engineering workshop. Demo address: Unit 4, Industrial Way (Sample).</p>
      </div>
      <div>
        <div class="font-bold uppercase tracking-wider text-white mb-2">Pages</div>
        <div class="flex flex-col gap-1.5">{"".join(f'<a href="{h}" class="hover:text-white">{lbl}</a>' for h,lbl in nav)}</div>
      </div>
      <div>
        <div class="font-bold uppercase tracking-wider text-white mb-2">Workshop Hours</div>
        <p>Mon–Fri: 08:00 – 18:00<br/>Saturday: 09:00 – 14:00<br/>Phone (Sample): +44 20 7946 0192</p>
      </div>
      <div>
        <div class="font-bold uppercase tracking-wider text-white mb-2">Template Metadata</div>
        <p class="f-mono text-[11px] text-zinc-500">ID: {tid}<br/>Standard: ENTIU 4.0 (6 Pages)<br/>All photos exclusive to this template.</p>
      </div>
    </div>
  </footer>
</body>
</html>"""

    # 1. index.html
    write(os.path.join(d, "index.html"), shell("index.html", "Precision Vehicle Engineering", "Independent performance garage and diagnostics workshop.", f"""
    <section class="relative overflow-hidden border-b border-white/10">
      <div class="mx-auto grid max-w-7xl gap-10 px-6 py-16 lg:grid-cols-12 lg:items-center">
        <div class="lg:col-span-6">
          <div class="f-mono text-[11px] uppercase tracking-widest text-rose-500">01 // PERFORMANCE &amp; OEM DIAGNOSTICS</div>
          <h1 class="mt-4 f-disp text-4xl font-extrabold leading-[1.02] tracking-tight text-white sm:text-6xl">
            Engineered maintenance for modern vehicles.
          </h1>
          <p class="mt-5 max-w-xl text-sm leading-relaxed text-zinc-400">
            Factory-grade telemetry diagnostics, OEM brake &amp; suspension calibration, and transparent fixed-bay servicing without main-dealer markups.
          </p>
          <div class="mt-8 flex flex-wrap gap-3">
            <a href="booking.html" class="bg-rose-600 px-6 py-3 text-xs font-bold uppercase tracking-wider text-white hover:bg-rose-500">Book Workshop Bay →</a>
            <a href="services.html" class="border border-white/20 px-6 py-3 text-xs font-bold uppercase tracking-wider text-white hover:border-white">Explore Services</a>
          </div>
          <div class="mt-10 grid grid-cols-3 gap-4 border-t border-white/10 pt-6 f-mono">
            <div><div class="text-xl font-bold text-white">6 Bays</div><div class="text-[11px] text-zinc-500">4-Post &amp; Alignment</div></div>
            <div><div class="text-xl font-bold text-white">OEM</div><div class="text-[11px] text-zinc-500">Diagnostic Suites</div></div>
            <div><div class="text-xl font-bold text-white">12 Mo</div><div class="text-[11px] text-zinc-500">Parts &amp; Labour</div></div>
          </div>
        </div>
        <div class="lg:col-span-6">
          <div class="relative border border-white/15 bg-zinc-900">
            <img src="{ph[0]}" alt="Performance vehicle inside workshop bay" class="h-[420px] w-full object-cover" />
          </div>
        </div>
      </div>
    </section>
    <section class="mx-auto max-w-7xl px-6 py-16">
      <div class="flex flex-wrap items-end justify-between gap-4 mb-10">
        <div>
          <span class="f-mono text-[11px] uppercase tracking-widest text-rose-500">CORE CAPABILITIES</span>
          <h2 class="mt-2 f-disp text-3xl font-extrabold text-white">Specialist bays built for accuracy</h2>
        </div>
        <a href="pricing.html" class="text-xs font-bold uppercase tracking-wider text-rose-400 hover:underline">View Sample Pricing →</a>
      </div>
      <div class="grid gap-6 md:grid-cols-3">
        <article class="border border-white/10 bg-zinc-950 p-5">
          <img src="{ph[1]}" alt="Engine bay inspection" class="h-44 w-full object-cover mb-4" />
          <h3 class="f-disp text-lg font-bold text-white">Scheduled Servicing</h3>
          <p class="mt-2 text-xs text-zinc-400 leading-relaxed">Manufacturer-spec oils, filters, digital service book updates, and 60-point chassis inspection.</p>
          <a href="services.html" class="mt-4 inline-block text-xs font-bold text-rose-400">Read technical scope →</a>
        </article>
        <article class="border border-white/10 bg-zinc-950 p-5">
          <img src="{ph[2]}" alt="Brake rotor and caliper service" class="h-44 w-full object-cover mb-4" />
          <h3 class="f-disp text-lg font-bold text-white">Brakes &amp; Chassis</h3>
          <p class="mt-2 text-xs text-zinc-400 leading-relaxed">High-carbon discs, ceramic pads, braided lines, coilover corner-weighting, and laser geometry.</p>
          <a href="services.html" class="mt-4 inline-block text-xs font-bold text-rose-400">Read technical scope →</a>
        </article>
        <article class="border border-white/10 bg-zinc-950 p-5">
          <img src="{ph[3]}" alt="Diagnostic telemetry workstation" class="h-44 w-full object-cover mb-4" />
          <h3 class="f-disp text-lg font-bold text-white">ECU &amp; Fault Telemetry</h3>
          <p class="mt-2 text-xs text-zinc-400 leading-relaxed">Oscilloscope testing, CAN-bus fault isolation, DPF diagnostics, and sensor calibration.</p>
          <a href="diagnostics.html" class="mt-4 inline-block text-xs font-bold text-rose-400">Inspect diagnostics lab →</a>
        </article>
      </div>
    </section>"""))

    # 2. about.html
    write(os.path.join(d, "about.html"), shell("about.html", "About Our Workshop", "Inside Korsak Performance engineering facility.", f"""
    <section class="mx-auto max-w-7xl px-6 py-16">
      <div class="grid gap-12 lg:grid-cols-12 items-center">
        <div class="lg:col-span-5">
          <span class="f-mono text-[11px] uppercase tracking-widest text-rose-500">02 // THE FACILITY</span>
          <h1 class="mt-3 f-disp text-4xl font-extrabold text-white">Cleanroom discipline in every service bay.</h1>
          <p class="mt-4 text-sm text-zinc-400 leading-relaxed">We founded this independent facility to deliver transparent mechanical diagnostics, documented torque specs, and direct technician communication.</p>
          <ul class="mt-6 space-y-2.5 text-xs text-zinc-300 f-mono">
            <li>[01] Photographic inspection report sent before work begins</li>
            <li>[02] Calibrated Hunter 4-wheel alignment &amp; corner scales</li>
            <li>[03] Dedicated EV &amp; hybrid high-voltage isolation bay</li>
          </ul>
        </div>
        <div class="lg:col-span-7 grid grid-cols-2 gap-4">
          <img src="{ph[4]}" alt="Sports car on workshop floor" class="h-64 w-full object-cover border border-white/10" />
          <img src="{ph[5]}" alt="Precision automotive detailing and inspection" class="h-64 w-full object-cover border border-white/10" />
        </div>
      </div>
    </section>"""))

    # 3. services.html
    write(os.path.join(d, "services.html"), shell("services.html", "Mechanical Services", "Full mechanical repair and maintenance catalog.", f"""
    <section class="mx-auto max-w-7xl px-6 py-16">
      <span class="f-mono text-[11px] uppercase tracking-widest text-rose-500">03 // FULL SERVICE CATALOGUE</span>
      <h1 class="mt-3 f-disp text-4xl font-extrabold text-white">Mechanical &amp; Electrical Engineering</h1>
      <div class="mt-10 divide-y divide-white/10 border-t border-b border-white/10">
        <div class="grid gap-4 py-6 md:grid-cols-12 items-center">
          <span class="f-mono text-xs text-rose-500 md:col-span-1">01</span>
          <h2 class="f-disp text-xl font-bold text-white md:col-span-4">Interim &amp; Major Servicing</h2>
          <p class="text-xs text-zinc-400 md:col-span-5">Full synthetic fluid service, spark plugs, brake fluid flush, cabin filtration, and digital service history update.</p>
          <div class="md:col-span-2 md:text-right"><a href="booking.html" class="text-xs font-bold text-rose-400">Book →</a></div>
        </div>
        <div class="grid gap-4 py-6 md:grid-cols-12 items-center">
          <span class="f-mono text-xs text-rose-500 md:col-span-1">02</span>
          <h2 class="f-disp text-xl font-bold text-white md:col-span-4">Timing Chains, Clutches &amp; Flywheels</h2>
          <p class="text-xs text-zinc-400 md:col-span-5">OEM tensioner kits, dual-mass flywheel replacements, and gearbox oil servicing with documented torque checks.</p>
          <div class="md:col-span-2 md:text-right"><a href="booking.html" class="text-xs font-bold text-rose-400">Book →</a></div>
        </div>
        <div class="grid gap-4 py-6 md:grid-cols-12 items-center">
          <span class="f-mono text-xs text-rose-500 md:col-span-1">03</span>
          <h2 class="f-disp text-xl font-bold text-white md:col-span-4">Suspension &amp; 4-Wheel Geometry</h2>
          <p class="text-xs text-zinc-400 md:col-span-5">Control arms, adaptive dampers, camber/toe laser alignment, and fast-road handling setup.</p>
          <div class="md:col-span-2 md:text-right"><a href="booking.html" class="text-xs font-bold text-rose-400">Book →</a></div>
        </div>
      </div>
      <div class="mt-10 grid gap-6 md:grid-cols-2">
        <img src="{ph[6]}" alt="Performance vehicle rear silhouette" class="h-64 w-full object-cover border border-white/10" />
        <img src="{ph[7]}" alt="Modern coupe exterior" class="h-64 w-full object-cover border border-white/10" />
      </div>
    </section>"""))

    # 4. diagnostics.html
    write(os.path.join(d, "diagnostics.html"), shell("diagnostics.html", "Vehicle Diagnostics Lab", "Dealer-level ECU telemetry and electrical fault finding.", f"""
    <section class="mx-auto max-w-5xl px-6 py-16">
      <span class="f-mono text-[11px] uppercase tracking-widest text-rose-500">04 // DIAGNOSTICS LAB</span>
      <h1 class="mt-3 f-disp text-4xl font-extrabold text-white">Root-Cause Fault Finding — No Parts Guessing</h1>
      <p class="mt-4 text-sm text-zinc-400 leading-relaxed">Generic code readers only show symptoms. Our diagnostics bay combines live waveform oscilloscope captures, smoke pressure leak testing, and manufacturer-level coding.</p>
      <div class="mt-10 grid gap-5 sm:grid-cols-2">
        <div class="border border-white/10 bg-zinc-950 p-6">
          <h2 class="f-disp text-lg font-bold text-white">Step 1: Full System Scan &amp; Live Data</h2>
          <p class="mt-2 text-xs text-zinc-400">Module-by-module health check across powertrain, ABS, airbag, battery management, and comfort systems.</p>
        </div>
        <div class="border border-white/10 bg-zinc-950 p-6">
          <h2 class="f-disp text-lg font-bold text-white">Step 2: Written Technical Report</h2>
          <p class="mt-2 text-xs text-zinc-400">You receive a clear breakdown of the confirmed root cause plus a fixed repair quotation before any parts are ordered.</p>
        </div>
      </div>
    </section>"""))

    # 5. pricing.html
    write(os.path.join(d, "pricing.html"), shell("pricing.html", "Guide Pricing", "Sample workshop service pricing tiers.", f"""
    <section class="mx-auto max-w-6xl px-6 py-16">
      <span class="f-mono text-[11px] uppercase tracking-widest text-rose-500">05 // ILLUSTRATIVE GUIDE PRICING</span>
      <h1 class="mt-3 f-disp text-4xl font-extrabold text-white">Transparent Fixed-Menu Rates</h1>
      <p class="mt-2 text-xs text-zinc-400">Sample demo pricing shown below — customize to your local currency and vehicle classes.</p>
      <div class="mt-8 overflow-x-auto border border-white/10">
        <table class="w-full text-left text-xs">
          <thead class="bg-zinc-900 f-mono uppercase text-zinc-400">
            <tr><th class="p-4">Service Package</th><th class="p-4">Included Scope</th><th class="p-4">Est. Time</th><th class="p-4 text-right">Sample Guide</th></tr>
          </thead>
          <tbody class="divide-y divide-white/10 text-zinc-300">
            <tr><td class="p-4 font-bold text-white">Diagnostic Session</td><td class="p-4">Full OEM scan + oscilloscope verification + written report</td><td class="p-4 f-mono">60 min</td><td class="p-4 text-right f-mono text-rose-400">From $85</td></tr>
            <tr><td class="p-4 font-bold text-white">Interim Service</td><td class="p-4">Synthetic oil, OEM filter, fluid top-up, 40-pt safety check</td><td class="p-4 f-mono">90 min</td><td class="p-4 text-right f-mono text-rose-400">From $180</td></tr>
            <tr><td class="p-4 font-bold text-white">Major Service</td><td class="p-4">Oil, air, cabin, fuel/spark plugs + brake fluid flush</td><td class="p-4 f-mono">3 hrs</td><td class="p-4 text-right f-mono text-rose-400">From $340</td></tr>
            <tr><td class="p-4 font-bold text-white">4-Wheel Laser Alignment</td><td class="p-4">Front &amp; rear camber, caster, and toe printout</td><td class="p-4 f-mono">45 min</td><td class="p-4 text-right f-mono text-rose-400">From $95</td></tr>
          </tbody>
        </table>
      </div>
    </section>"""))

    # 6. booking.html
    write(os.path.join(d, "booking.html"), shell("booking.html", "Book a Workshop Bay", "Schedule your vehicle service or diagnostic slot.", """
    <section class="mx-auto max-w-3xl px-6 py-16">
      <span class="f-mono text-[11px] uppercase tracking-widest text-rose-500">06 // BAY RESERVATION (DEMO FORM)</span>
      <h1 class="mt-3 f-disp text-4xl font-extrabold text-white">Schedule Your Vehicle</h1>
      <p class="mt-2 text-xs text-zinc-400">Interactive demo form — connect to your preferred email endpoint or booking backend upon launch.</p>
      <form onsubmit="event.preventDefault();document.getElementById('bkMsg').textContent='✓ Demo request validated (connect form backend on deployment).';" class="mt-8 space-y-4 border border-white/10 bg-zinc-950 p-6">
        <div class="grid gap-4 sm:grid-cols-2">
          <div><label class="block text-[11px] font-bold uppercase text-zinc-400 mb-1">Full Name</label><input required class="w-full border border-white/15 bg-black px-3.5 py-2.5 text-xs text-white" placeholder="Alex Mercer" /></div>
          <div><label class="block text-[11px] font-bold uppercase text-zinc-400 mb-1">Email</label><input required type="email" class="w-full border border-white/15 bg-black px-3.5 py-2.5 text-xs text-white" placeholder="name@example.com" /></div>
        </div>
        <div class="grid gap-4 sm:grid-cols-2">
          <div><label class="block text-[11px] font-bold uppercase text-zinc-400 mb-1">Vehicle Make &amp; Model</label><input required class="w-full border border-white/15 bg-black px-3.5 py-2.5 text-xs text-white" placeholder="e.g. BMW M340i (2022)" /></div>
          <div><label class="block text-[11px] font-bold uppercase text-zinc-400 mb-1">Service Type</label><select class="w-full border border-white/15 bg-black px-3.5 py-2.5 text-xs text-white"><option>Diagnostics Lab</option><option>Interim / Major Service</option><option>Brakes &amp; Suspension</option></select></div>
        </div>
        <div><label class="block text-[11px] font-bold uppercase text-zinc-400 mb-1">Symptoms / Notes</label><textarea rows="3" class="w-full border border-white/15 bg-black px-3.5 py-2.5 text-xs text-white" placeholder="Describe your service requirements..."></textarea></div>
        <button type="submit" class="w-full bg-rose-600 py-3 text-xs font-bold uppercase tracking-wider text-white hover:bg-rose-500 cursor-pointer">Request Bay Slot →</button>
        <div id="bkMsg" class="text-xs font-semibold text-emerald-400 min-h-[16px]"></div>
      </form>
    </section>"""))

    write(os.path.join(d, "manifest.json"), json.dumps({
        "template_id": tid, "version": "1.0.0", "industry": "Automotive Workshop",
        "creative_direction": "Motorsport Performance Dark", "pages": [h for h,_ in nav],
        "unique_images": len(ph), "demo_brand": "Korsak Performance (Sample)"
    }, indent=2))
    write(os.path.join(d, "README.md"), f"# {tid} — Korsak Performance Garage (ENTIU 4.0)\n\n6-page responsive HTML5 template. Open `index.html` locally or deploy directly to Cloudflare Pages, Netlify, or any static host. Replace demo contact details and connect `booking.html` form action to your backend/email handler.")

# ==============================================================================
# 2. ENTIU-GASTRO-001 — Maison Verre (Warm Ivory Editorial Restaurant)
# ==============================================================================
def build_gastro():
    tid = "ENTIU-GASTRO-001"
    d = os.path.join(V4_DIR, tid)
    ph = PHOTOS[tid]
    nav = [
        ("index.html", "Home"),
        ("about.html", "Story"),
        ("menu.html", "Food Menu"),
        ("drinks.html", "Cellar"),
        ("events.html", "Private Dining"),
        ("reservations.html", "Reserve"),
    ]
    def shell(active, title, desc, body):
        links = "".join(
            f'<a href="{h}" class="{"text-stone-950 font-bold underline underline-offset-4" if h==active else "text-stone-600 hover:text-stone-950"} transition">{lbl}</a>'
            for h, lbl in nav
        )
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title} — Maison Verre (ENTIU Demo)</title>
  <meta name="description" content="{desc}" />
  <meta name="robots" content="noindex, nofollow" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;0,700;1,500&family=DM+Sans:wght@400;500;700&display=swap" rel="stylesheet" />
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    body {{ background:#f8f5ef; color:#1f241f; font-family:'DM Sans',sans-serif; }}
    .f-serif {{ font-family:'Cormorant Garamond',serif; }}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation:none!important; transition:none!important; }} }}
  </style>
</head>
<body class="min-h-screen flex flex-col">
  <div class="bg-[#1f2d24] px-4 py-1.5 text-center text-[11px] text-amber-100/90">
    ENTIU 4.0 Reference Demo (`{tid}`) — Illustrative restaurant concept &amp; sample menu.
  </div>
  <header class="border-b border-stone-300/80 bg-[#f8f5ef]/95 backdrop-blur-md">
    <div class="mx-auto max-w-6xl px-6 py-5 text-center">
      <a href="index.html" class="f-serif text-3xl font-semibold tracking-wide text-stone-950">MAISON VERRE</a>
      <nav class="mt-4 flex flex-wrap items-center justify-center gap-6 text-xs uppercase tracking-[0.16em]">{links}</nav>
    </div>
  </header>
  <main class="flex-1">{body}</main>
  <footer class="border-t border-stone-300 bg-[#1f2d24] py-12 text-xs text-stone-300">
    <div class="mx-auto max-w-6xl px-6 flex flex-col md:flex-row justify-between gap-6">
      <div>
        <div class="f-serif text-2xl text-white">MAISON VERRE</div>
        <p class="mt-2 text-stone-400">Seasonal Bistro &amp; Wine Room · Sample Address: 18 Rue de la Paix (Illustrative)</p>
      </div>
      <div class="flex flex-wrap gap-5 items-center">{"".join(f'<a href="{h}" class="hover:text-white">{lbl}</a>' for h,lbl in nav)}</div>
    </div>
  </footer>
</body>
</html>"""

    write(os.path.join(d, "index.html"), shell("index.html", "Seasonal Dining & Wine", "Contemporary seasonal bistro and wine cellar.", f"""
    <section class="relative">
      <img src="{ph[0]}" alt="Seasonal fine dining plated dish" class="h-[520px] w-full object-cover" />
      <div class="mx-auto -mt-20 relative z-10 max-w-3xl bg-[#f8f5ef] border border-stone-300 p-8 sm:p-12 text-center shadow-lg">
        <div class="text-[11px] uppercase tracking-[0.22em] text-amber-800 font-bold">AUTUMN / WINTER TASTING</div>
        <h1 class="mt-3 f-serif text-4xl sm:text-6xl font-semibold text-stone-950 leading-tight">Fire, harvest &amp; quiet hospitality.</h1>
        <p class="mt-4 text-sm text-stone-600 leading-relaxed">A wood-fired seasonal kitchen celebrating small-scale growers, coastal seafood, and low-intervention European wines.</p>
        <div class="mt-7 flex justify-center gap-4">
          <a href="reservations.html" class="bg-[#1f2d24] px-6 py-3 text-xs font-bold uppercase tracking-widest text-white hover:bg-stone-800">Book a Table</a>
          <a href="menu.html" class="border border-stone-900 px-6 py-3 text-xs font-bold uppercase tracking-widest text-stone-950 hover:bg-stone-200">Read Menu</a>
        </div>
      </div>
    </section>
    <section class="mx-auto max-w-6xl px-6 py-20 grid gap-10 md:grid-cols-2 items-center">
      <img src="{ph[1]}" alt="Restaurant table setting with wine glasses" class="h-[420px] w-full object-cover" />
      <div>
        <span class="text-[11px] uppercase tracking-[0.2em] text-amber-800 font-bold">THE KITCHEN</span>
        <h2 class="mt-3 f-serif text-4xl font-semibold text-stone-950">Menus written each morning from local markets.</h2>
        <p class="mt-4 text-sm text-stone-600 leading-relaxed">Our tasting menu evolves weekly with peak-season produce. Explore our full evening courses, cellar pairings, or private salon dining.</p>
        <div class="mt-6 flex gap-6 text-xs font-bold uppercase tracking-widest text-stone-950">
          <a href="about.html" class="underline underline-offset-4">Our Story →</a>
          <a href="drinks.html" class="underline underline-offset-4">Wine Cellar →</a>
        </div>
      </div>
    </section>"""))

    write(os.path.join(d, "about.html"), shell("about.html", "Our Story", "Meet the growers and culinary philosophy.", f"""
    <section class="mx-auto max-w-5xl px-6 py-16">
      <div class="text-center max-w-2xl mx-auto">
        <span class="text-[11px] uppercase tracking-[0.2em] text-amber-800 font-bold">CULINARY PHILOSOPHY</span>
        <h1 class="mt-3 f-serif text-5xl font-semibold text-stone-950">Rooted in craft &amp; provenance.</h1>
        <p class="mt-4 text-sm text-stone-600 leading-relaxed">Maison Verre pairs open-hearth cooking with unhurried service in a sunlit dining room designed for long evenings.</p>
      </div>
      <div class="mt-12 grid gap-6 md:grid-cols-2">
        <img src="{ph[3]}" alt="Warm sunlit restaurant dining room" class="h-80 w-full object-cover" />
        <img src="{ph[5]}" alt="Intimate bistro seating" class="h-80 w-full object-cover" />
      </div>
    </section>"""))

    write(os.path.join(d, "menu.html"), shell("menu.html", "Evening Menu", "Seasonal tasting and a la carte dining menu.", f"""
    <section class="mx-auto max-w-5xl px-6 py-16">
      <div class="text-center">
        <span class="text-[11px] uppercase tracking-[0.2em] text-amber-800 font-bold">SAMPLE SEASONAL MENU</span>
        <h1 class="mt-2 f-serif text-5xl font-semibold text-stone-950">Evening Courses</h1>
      </div>
      <div class="mt-12 grid gap-12 md:grid-cols-2">
        <div class="space-y-6">
          <h2 class="f-serif text-2xl font-semibold border-b border-stone-300 pb-2">First Courses</h2>
          <div><div class="flex justify-between font-bold text-sm"><span>Charred Leek &amp; Hazelnut Velouté</span><span>$16</span></div><p class="text-xs text-stone-600 mt-1">Brown butter oil, aged sourdough crumb (V).</p></div>
          <div><div class="flex justify-between font-bold text-sm"><span>Hand-Dived Scallop Crudo</span><span>$22</span></div><p class="text-xs text-stone-600 mt-1">Bergamot dressing, pickled fennel, cold-pressed olive oil.</p></div>
          <h2 class="f-serif text-2xl font-semibold border-b border-stone-300 pb-2 pt-4">Wood-Fired Mains</h2>
          <div><div class="flex justify-between font-bold text-sm"><span>Dry-Aged Ribeye for Two</span><span>$78</span></div><p class="text-xs text-stone-600 mt-1">Bone marrow jus, rosemary pommes Anna, charred greens.</p></div>
          <div><div class="flex justify-between font-bold text-sm"><span>Wild Mushroom &amp; Truffle Risotto</span><span>$32</span></div><p class="text-xs text-stone-600 mt-1">Acquerello rice, 24-month aged Comté, thyme oil (V).</p></div>
        </div>
        <div class="space-y-5">
          <img src="{ph[2]}" alt="Wood-fired main course" class="h-64 w-full object-cover" />
          <img src="{ph[6]}" alt="Fresh seasonal culinary plate" class="h-64 w-full object-cover" />
        </div>
      </div>
    </section>"""))

    write(os.path.join(d, "drinks.html"), shell("drinks.html", "Wine Cellar & Botanicals", "Curated wine pairings and zero-proof cocktails.", f"""
    <section class="mx-auto max-w-5xl px-6 py-16 grid gap-10 md:grid-cols-12 items-center">
      <div class="md:col-span-6 space-y-5">
        <span class="text-[11px] uppercase tracking-[0.2em] text-amber-800 font-bold">CELLAR LIST</span>
        <h1 class="f-serif text-5xl font-semibold text-stone-950">Old-World Vintages &amp; Botanical Pairings</h1>
        <p class="text-sm text-stone-600 leading-relaxed">Our sommelier curates 140+ grower bottles alongside house-infused non-alcoholic shrubs and teas.</p>
        <ul class="space-y-3 text-xs border-t border-stone-300 pt-4">
          <li class="flex justify-between"><strong>5-Glass Sommelier Pairing</strong><span>$58</span></li>
          <li class="flex justify-between"><strong>Zero-Proof Botanical Flight</strong><span>$36</span></li>
          <li class="flex justify-between"><strong>House Aperitif Spritz</strong><span>$14</span></li>
        </ul>
      </div>
      <div class="md:col-span-6 grid gap-4">
        <img src="{ph[4]}" alt="Red wine being poured in glass" class="h-56 w-full object-cover" />
        <img src="{ph[7]}" alt="Craft cocktail on marble bar" class="h-56 w-full object-cover" />
      </div>
    </section>"""))

    write(os.path.join(d, "events.html"), shell("events.html", "Private Dining & Events", "Host intimate celebrations in our private salon.", """
    <section class="mx-auto max-w-4xl px-6 py-16">
      <span class="text-[11px] uppercase tracking-[0.2em] text-amber-800 font-bold">PRIVATE SALON</span>
      <h1 class="mt-2 f-serif text-5xl font-semibold text-stone-950">Gatherings of 10 to 36 Guests</h1>
      <p class="mt-4 text-sm text-stone-600 leading-relaxed">Our glass-walled private dining room offers bespoke tasting menus, dedicated service staff, and curated floral tablescapes.</p>
      <div class="mt-8 grid gap-6 sm:grid-cols-2">
        <div class="border border-stone-300 bg-white p-6"><h2 class="f-serif text-2xl font-semibold">The Glass Salon</h2><p class="mt-2 text-xs text-stone-600">Seated capacity up to 18 guests · Custom printed menus included.</p></div>
        <div class="border border-stone-300 bg-white p-6"><h2 class="f-serif text-2xl font-semibold">Full Dining Room Buyout</h2><p class="mt-2 text-xs text-stone-600">Up to 48 seated guests · Dedicated sommelier &amp; acoustic playlist.</p></div>
      </div>
    </section>"""))

    write(os.path.join(d, "reservations.html"), shell("reservations.html", "Table Reservations", "Book your dinner or lunch table.", """
    <section class="mx-auto max-w-2xl px-6 py-16">
      <div class="text-center">
        <span class="text-[11px] uppercase tracking-[0.2em] text-amber-800 font-bold">RESERVATIONS (DEMO FORM)</span>
        <h1 class="mt-2 f-serif text-5xl font-semibold text-stone-950">Reserve Your Table</h1>
      </div>
      <form onsubmit="event.preventDefault();document.getElementById('resMsg').textContent='✓ Demo reservation received (connect OpenTable/Resy/email on launch).';" class="mt-8 space-y-4 border border-stone-300 bg-white p-8">
        <div class="grid gap-4 sm:grid-cols-2">
          <div><label class="block text-[11px] font-bold uppercase text-stone-600 mb-1">Guest Name</label><input required class="w-full border border-stone-300 px-3 py-2.5 text-xs" placeholder="Claire Laurent" /></div>
          <div><label class="block text-[11px] font-bold uppercase text-stone-600 mb-1">Email</label><input required type="email" class="w-full border border-stone-300 px-3 py-2.5 text-xs" placeholder="guest@example.com" /></div>
        </div>
        <div class="grid gap-4 sm:grid-cols-3">
          <div><label class="block text-[11px] font-bold uppercase text-stone-600 mb-1">Guests</label><select class="w-full border border-stone-300 px-3 py-2.5 text-xs"><option>2 Guests</option><option>4 Guests</option><option>6 Guests</option></select></div>
          <div><label class="block text-[11px] font-bold uppercase text-stone-600 mb-1">Date</label><input type="date" class="w-full border border-stone-300 px-3 py-2.5 text-xs" /></div>
          <div><label class="block text-[11px] font-bold uppercase text-stone-600 mb-1">Seating</label><select class="w-full border border-stone-300 px-3 py-2.5 text-xs"><option>19:00</option><option>20:00</option><option>21:00</option></select></div>
        </div>
        <button type="submit" class="w-full bg-[#1f2d24] py-3 text-xs font-bold uppercase tracking-widest text-white hover:bg-stone-800 cursor-pointer">Request Table →</button>
        <div id="resMsg" class="text-xs font-bold text-emerald-800 min-h-[16px]"></div>
      </form>
    </section>"""))

    write(os.path.join(d, "manifest.json"), json.dumps({
        "template_id": tid, "version": "1.0.0", "industry": "Fine Dining Restaurant",
        "creative_direction": "Warm Ivory Editorial Magazine", "pages": [h for h,_ in nav],
        "unique_images": len(ph), "demo_brand": "Maison Verre (Sample)"
    }, indent=2))
    write(os.path.join(d, "README.md"), f"# {tid} — Maison Verre Restaurant (ENTIU 4.0)\n\n6-page editorial restaurant template. Open `index.html` or upload to any static host. Replace menu items and connect `reservations.html` to OpenTable, Resy, or your email handler.")

# ==============================================================================
# 3. ENTIU-BUILD-001 — Nordhaus Construction (Stark Swiss Architectural Grid)
# ==============================================================================
def build_construction():
    tid = "ENTIU-BUILD-001"
    d = os.path.join(V4_DIR, tid)
    ph = PHOTOS[tid]
    nav = [
        ("index.html", "01 Home"),
        ("about.html", "02 Studio"),
        ("services.html", "03 Services"),
        ("projects.html", "04 Projects"),
        ("project-detail.html", "05 Case Study"),
        ("quote.html", "06 Quote"),
    ]
    def shell(active, title, desc, body):
        links = "".join(
            f'<a href="{h}" class="{"bg-zinc-950 text-white" if h==active else "text-zinc-700 hover:bg-zinc-100"} px-3 py-1.5 text-xs font-semibold transition">{lbl}</a>'
            for h, lbl in nav
        )
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title} — Nordhaus Build (ENTIU Demo)</title>
  <meta name="description" content="{desc}" />
  <meta name="robots" content="noindex, nofollow" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet" />
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    body {{ background:#ffffff; color:#111111; font-family:'Inter',sans-serif; }}
    .f-swiss {{ font-family:'Space Grotesk',sans-serif; }}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation:none!important; transition:none!important; }} }}
  </style>
</head>
<body class="min-h-screen flex flex-col">
  <div class="bg-blue-700 px-4 py-1 text-center text-[11px] font-medium text-white">
    ENTIU 4.0 Reference Demo (`{tid}`) — Illustrative construction &amp; architecture studio.
  </div>
  <header class="border-b-2 border-zinc-950 bg-white">
    <div class="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6 py-4">
      <a href="index.html" class="f-swiss text-xl font-bold tracking-tight text-zinc-950">NORDHAUS<span class="text-blue-700">/BUILD</span></a>
      <nav class="flex flex-wrap items-center gap-1">{links}</nav>
    </div>
  </header>
  <main class="flex-1">{body}</main>
  <footer class="border-t-2 border-zinc-950 bg-[#f4f4f2] py-10 text-xs text-zinc-600">
    <div class="mx-auto max-w-7xl px-6 flex flex-wrap justify-between gap-4">
      <span class="font-bold text-zinc-950">NORDHAUS ARCHITECTURAL BUILD (DEMO)</span>
      <span>Template {tid} · 6 Real Subpages · Swiss Grid Architecture</span>
    </div>
  </footer>
</body>
</html>"""

    write(os.path.join(d, "index.html"), shell("index.html", "Architectural Design & Build", "Structural extensions, bespoke residences and commercial construction.", f"""
    <section class="border-b-2 border-zinc-950">
      <div class="mx-auto max-w-7xl px-6 py-16">
        <div class="grid gap-8 lg:grid-cols-12 items-end">
          <div class="lg:col-span-8">
            <div class="text-xs font-bold uppercase tracking-widest text-blue-700">SWISS PRECISION · DESIGN-BUILD</div>
            <h1 class="mt-3 f-swiss text-5xl sm:text-7xl font-bold leading-[0.96] tracking-tight text-zinc-950">Structural architecture built on fixed timelines.</h1>
          </div>
          <div class="lg:col-span-4 space-y-4">
            <p class="text-sm text-zinc-600 leading-relaxed">Full-scope residential extensions, concrete &amp; timber renovations, and turnkey commercial fit-outs managed under one structural contract.</p>
            <a href="quote.html" class="inline-block bg-blue-700 px-6 py-3 text-xs font-bold uppercase tracking-wider text-white hover:bg-blue-800">Start Project Scope →</a>
          </div>
        </div>
        <div class="mt-10 grid gap-4 md:grid-cols-12">
          <img src="{ph[0]}" alt="Modern architectural residential facade" class="md:col-span-8 h-[420px] w-full object-cover border border-zinc-950" />
          <div class="md:col-span-4 flex flex-col justify-between border border-zinc-950 bg-[#f4f4f2] p-6">
            <div>
              <div class="text-xs font-bold uppercase text-blue-700">FEATURED CASE STUDY</div>
              <h2 class="mt-2 f-swiss text-2xl font-bold">Villa K — Cantilever Extension</h2>
              <p class="mt-2 text-xs text-zinc-600">210 m² steel-and-glass structural extension delivered in 22 weeks.</p>
            </div>
            <a href="project-detail.html" class="mt-6 inline-block border-2 border-zinc-950 px-4 py-2 text-center text-xs font-bold hover:bg-zinc-950 hover:text-white">Inspect Full Case Study →</a>
          </div>
        </div>
      </div>
    </section>"""))

    write(os.path.join(d, "about.html"), shell("about.html", "Our Studio & Engineering", "Methodology and structural standards.", f"""
    <section class="mx-auto max-w-7xl px-6 py-16 grid gap-12 lg:grid-cols-12">
      <div class="lg:col-span-5">
        <div class="text-xs font-bold uppercase text-blue-700">02 / STUDIO METHODOLOGY</div>
        <h1 class="mt-3 f-swiss text-4xl font-bold">One accountable team from blueprints to handover.</h1>
        <p class="mt-4 text-sm text-zinc-600 leading-relaxed">By uniting structural engineers, site managers, and architectural joiners, we eliminate subcontractor delays and surprise cost overruns.</p>
      </div>
      <div class="lg:col-span-7 grid gap-4 sm:grid-cols-2">
        <img src="{ph[2]}" alt="Architectural blueprints and structural review" class="h-64 w-full object-cover border border-zinc-950" />
        <img src="{ph[5]}" alt="Active structural construction site" class="h-64 w-full object-cover border border-zinc-950" />
      </div>
    </section>"""))

    write(os.path.join(d, "services.html"), shell("services.html", "Construction Services", "Residential extensions, refurbishments and structural works.", f"""
    <section class="mx-auto max-w-7xl px-6 py-16">
      <div class="text-xs font-bold uppercase text-blue-700">03 / CORE DISCIPLINES</div>
      <h1 class="mt-2 f-swiss text-4xl font-bold">Structural &amp; Turnkey Capabilities</h1>
      <div class="mt-10 grid gap-6 md:grid-cols-3">
        <div class="border-2 border-zinc-950 p-6"><div class="text-xs font-bold text-blue-700">A / RESIDENTIAL</div><h2 class="mt-2 f-swiss text-xl font-bold">Architectural Extensions</h2><p class="mt-2 text-xs text-zinc-600">Steel portal frames, glazing systems, thermal envelopes, and full interior completion.</p></div>
        <div class="border-2 border-zinc-950 p-6"><div class="text-xs font-bold text-blue-700">B / RENOVATION</div><h2 class="mt-2 f-swiss text-xl font-bold">Full Structural Refurbishments</h2><p class="mt-2 text-xs text-zinc-600">Load-bearing reconfigurations, acoustic insulation, MEP upgrades, and bespoke joinery.</p></div>
        <div class="border-2 border-zinc-950 p-6"><div class="text-xs font-bold text-blue-700">C / COMMERCIAL</div><h2 class="mt-2 f-swiss text-xl font-bold">Studio &amp; Office Fit-Outs</h2><p class="mt-2 text-xs text-zinc-600">Acoustic glazing, exposed concrete finishes, lighting grids, and compliance sign-off.</p></div>
      </div>
    </section>"""))

    write(os.path.join(d, "projects.html"), shell("projects.html", "Selected Projects", "Portfolio of architectural construction works.", f"""
    <section class="mx-auto max-w-7xl px-6 py-16">
      <div class="text-xs font-bold uppercase text-blue-700">04 / PORTFOLIO</div>
      <h1 class="mt-2 f-swiss text-4xl font-bold">Selected Architectural Works (Illustrative)</h1>
      <div class="mt-10 grid gap-6 md:grid-cols-2">
        <a href="project-detail.html" class="group border-2 border-zinc-950 block">
          <img src="{ph[1]}" alt="Modern residential home exterior" class="h-72 w-full object-cover" />
          <div class="p-5 flex justify-between items-center"><div><h2 class="f-swiss text-lg font-bold">Villa K — Structural Extension</h2><p class="text-xs text-zinc-500">210 m² · 22 Weeks · Residential</p></div><span class="text-xs font-bold text-blue-700">Inspect →</span></div>
        </a>
        <a href="project-detail.html" class="group border-2 border-zinc-950 block">
          <img src="{ph[3]}" alt="Minimalist concrete villa with pool" class="h-72 w-full object-cover" />
          <div class="p-5 flex justify-between items-center"><div><h2 class="f-swiss text-lg font-bold">Courtyard Residence 04</h2><p class="text-xs text-zinc-500">340 m² · 34 Weeks · New Build</p></div><span class="text-xs font-bold text-blue-700">Inspect →</span></div>
        </a>
        <a href="project-detail.html" class="group border-2 border-zinc-950 block">
          <img src="{ph[4]}" alt="Bright architectural interior living space" class="h-72 w-full object-cover" />
          <div class="p-5 flex justify-between items-center"><div><h2 class="f-swiss text-lg font-bold">Loft &amp; Atrium Conversion</h2><p class="text-xs text-zinc-500">165 m² · 16 Weeks · Renovation</p></div><span class="text-xs font-bold text-blue-700">Inspect →</span></div>
        </a>
        <a href="project-detail.html" class="group border-2 border-zinc-950 block">
          <img src="{ph[7]}" alt="Contemporary glass office tower" class="h-72 w-full object-cover" />
          <div class="p-5 flex justify-between items-center"><div><h2 class="f-swiss text-lg font-bold">Atrium Workspace HQ</h2><p class="text-xs text-zinc-500">520 m² · 20 Weeks · Commercial</p></div><span class="text-xs font-bold text-blue-700">Inspect →</span></div>
        </a>
      </div>
    </section>"""))

    write(os.path.join(d, "project-detail.html"), shell("project-detail.html", "Case Study: Villa K", "Detailed architectural case study.", f"""
    <section class="mx-auto max-w-5xl px-6 py-16">
      <div class="text-xs font-bold uppercase text-blue-700">05 / CASE STUDY</div>
      <h1 class="mt-2 f-swiss text-4xl sm:text-5xl font-bold">Villa K — Cantilever Glass Extension</h1>
      <div class="mt-6 grid grid-cols-3 gap-4 border-y-2 border-zinc-950 py-4 text-xs">
        <div><span class="text-zinc-500 block">Floor Area</span><strong>210 m²</strong></div>
        <div><span class="text-zinc-500 block">Duration</span><strong>22 Weeks</strong></div>
        <div><span class="text-zinc-500 block">Structure</span><strong>Steel + Triple Glazing</strong></div>
      </div>
      <img src="{ph[6]}" alt="Completed architectural home interior" class="mt-8 h-[420px] w-full object-cover border border-zinc-950" />
      <p class="mt-6 text-sm text-zinc-700 leading-relaxed">The brief called for a column-free rear living pavilion opening onto a terraced garden. Structural steel beams were recessed into the ceiling plane to achieve uninterrupted floor-to-ceiling sightlines.</p>
      <a href="quote.html" class="mt-8 inline-block bg-zinc-950 px-6 py-3 text-xs font-bold uppercase tracking-wider text-white">Discuss a Similar Project →</a>
    </section>"""))

    write(os.path.join(d, "quote.html"), shell("quote.html", "Request Project Quote", "Submit your architectural plans or project scope.", """
    <section class="mx-auto max-w-3xl px-6 py-16">
      <div class="text-xs font-bold uppercase text-blue-700">06 / PROJECT SCOPE (DEMO FORM)</div>
      <h1 class="mt-2 f-swiss text-4xl font-bold">Request a Structural Consultation</h1>
      <form onsubmit="event.preventDefault();document.getElementById('qMsg').textContent='✓ Demo project brief validated (connect email/CRM backend on launch).';" class="mt-8 space-y-4 border-2 border-zinc-950 bg-[#f4f4f2] p-6">
        <div class="grid gap-4 sm:grid-cols-2">
          <div><label class="block text-xs font-bold mb-1">Your Name</label><input required class="w-full border border-zinc-950 bg-white px-3 py-2 text-xs" placeholder="Henrik Lind" /></div>
          <div><label class="block text-xs font-bold mb-1">Email Address</label><input required type="email" class="w-full border border-zinc-950 bg-white px-3 py-2 text-xs" placeholder="client@example.com" /></div>
        </div>
        <div class="grid gap-4 sm:grid-cols-2">
          <div><label class="block text-xs font-bold mb-1">Project Type</label><select class="w-full border border-zinc-950 bg-white px-3 py-2 text-xs"><option>Structural Extension</option><option>Full Renovation</option><option>Commercial Fit-Out</option></select></div>
          <div><label class="block text-xs font-bold mb-1">Estimated Area (m²)</label><input class="w-full border border-zinc-950 bg-white px-3 py-2 text-xs" placeholder="e.g. 150 m²" /></div>
        </div>
        <div><label class="block text-xs font-bold mb-1">Scope &amp; Timeline</label><textarea rows="3" class="w-full border border-zinc-950 bg-white px-3 py-2 text-xs" placeholder="Share whether architectural drawings are ready..."></textarea></div>
        <button type="submit" class="w-full bg-blue-700 py-3 text-xs font-bold uppercase tracking-wider text-white hover:bg-blue-800 cursor-pointer">Submit Project Scope →</button>
        <div id="qMsg" class="text-xs font-bold text-emerald-700 min-h-[16px]"></div>
      </form>
    </section>"""))

    write(os.path.join(d, "manifest.json"), json.dumps({
        "template_id": tid, "version": "1.0.0", "industry": "Architecture & Construction",
        "creative_direction": "Stark Swiss Grid Monochrome", "pages": [h for h,_ in nav],
        "unique_images": len(ph), "demo_brand": "Nordhaus Build (Sample)"
    }, indent=2))
    write(os.path.join(d, "README.md"), f"# {tid} — Nordhaus Architectural Build (ENTIU 4.0)\n\n6-page Swiss-grid construction & architecture template. Open `index.html` or deploy to any static host.")

def build_gallery():
    write(os.path.join(ROOT, "reference-gallery.html"), """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>ENTIU 4.0 — Reference Collection Review Gallery (Batch 1)</title>
  <meta name="robots" content="noindex, nofollow" />
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-[#090b10] text-zinc-100 font-sans antialiased">
  <header class="border-b border-white/10 px-6 py-5">
    <div class="mx-auto flex max-w-6xl items-center justify-between">
      <div>
        <div class="text-[11px] font-bold uppercase tracking-widest text-emerald-400">ENTIU GLOBAL 4.0 · OWNER REVIEW</div>
        <h1 class="text-2xl font-extrabold text-white">Reference Collection — Batch 1 (3 Independent 6-Page Templates)</h1>
      </div>
      <a href="index.html" class="rounded-full border border-white/20 px-4 py-2 text-xs font-bold text-white hover:bg-white/10">← Storefront</a>
    </div>
  </header>
  <main class="mx-auto max-w-6xl px-6 py-10 grid gap-8 md:grid-cols-3">
    <article class="rounded-2xl border border-white/10 bg-zinc-900 overflow-hidden flex flex-col">
      <img src="templates/v4/ENTIU-AUTO-001/screenshots/desktop_1440.png" alt="ENTIU-AUTO-001 preview" class="h-48 w-full object-cover border-b border-white/10" />
      <div class="p-5 flex-1 flex flex-col justify-between">
        <div>
          <span class="text-[10px] font-mono font-bold text-rose-400">ENTIU-AUTO-001 · 6 PAGES · 8 UNIQUE PHOTOS</span>
          <h2 class="mt-1 text-lg font-extrabold text-white">Korsak Performance Garage</h2>
          <p class="mt-1 text-xs text-zinc-400">Dark Motorsport Precision. Home, Workshop, Services, Diagnostics Lab, Fixed Pricing, Bay Booking.</p>
        </div>
        <a href="templates/v4/ENTIU-AUTO-001/index.html" target="_blank" class="mt-5 block rounded-full bg-white py-2.5 text-center text-xs font-extrabold text-zinc-950 hover:bg-emerald-300">Open Live 6-Page Demo ↗</a>
      </div>
    </article>
    <article class="rounded-2xl border border-white/10 bg-zinc-900 overflow-hidden flex flex-col">
      <img src="templates/v4/ENTIU-GASTRO-001/screenshots/desktop_1440.png" alt="ENTIU-GASTRO-001 preview" class="h-48 w-full object-cover border-b border-white/10" />
      <div class="p-5 flex-1 flex flex-col justify-between">
        <div>
          <span class="text-[10px] font-mono font-bold text-amber-300">ENTIU-GASTRO-001 · 6 PAGES · 8 UNIQUE PHOTOS</span>
          <h2 class="mt-1 text-lg font-extrabold text-white">Maison Verre Fine Dining</h2>
          <p class="mt-1 text-xs text-zinc-400">Warm Ivory Editorial Magazine. Home, Story, Evening Menu, Wine Cellar, Private Salon, Reservations.</p>
        </div>
        <a href="templates/v4/ENTIU-GASTRO-001/index.html" target="_blank" class="mt-5 block rounded-full bg-white py-2.5 text-center text-xs font-extrabold text-zinc-950 hover:bg-emerald-300">Open Live 6-Page Demo ↗</a>
      </div>
    </article>
    <article class="rounded-2xl border border-white/10 bg-zinc-900 overflow-hidden flex flex-col">
      <img src="templates/v4/ENTIU-BUILD-001/screenshots/desktop_1440.png" alt="ENTIU-BUILD-001 preview" class="h-48 w-full object-cover border-b border-white/10" />
      <div class="p-5 flex-1 flex flex-col justify-between">
        <div>
          <span class="text-[10px] font-mono font-bold text-sky-400">ENTIU-BUILD-001 · 6 PAGES · 8 UNIQUE PHOTOS</span>
          <h2 class="mt-1 text-lg font-extrabold text-white">Nordhaus Architectural Build</h2>
          <p class="mt-1 text-xs text-zinc-400">Stark Swiss Grid Monochrome. Home, Studio, Services, Projects, Case Study, Project Scope Quote.</p>
        </div>
        <a href="templates/v4/ENTIU-BUILD-001/index.html" target="_blank" class="mt-5 block rounded-full bg-white py-2.5 text-center text-xs font-extrabold text-zinc-950 hover:bg-emerald-300">Open Live 6-Page Demo ↗</a>
      </div>
    </article>
  </main>
</body>
</html>""")

if __name__ == "__main__":
    build_auto()
    build_gastro()
    build_construction()
    build_gallery()
    print("Built 3 distinct 6-page ENTIU 4.0 reference templates (18 business pages, 24 unique images) + reference-gallery.html.")
