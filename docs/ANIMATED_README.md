<p align="center">
  <img src="../assets/banner.svg" alt="X OTC Top List Bot — animated banner for @play_wallst" width="820"/>
</p>

<p align="center">
  <strong>X OTC Top List Bot</strong> · credit <a href="https://x.com/play_wallst">@play_wallst</a>
</p>

# X OTC Top List Bot — Animated Showcase

This page demonstrates the **animated SVG banner** used in the GitHub README. GitHub renders SMIL animations in SVG when embedded as an image.

## Preview

The banner includes:

- **Gradient title** — “X OTC Top List Bot” with subtle pulse
- **@play_wallst credit** — displayed under the title
- **Animated chart bars** simulating volume activity
- **Scrolling ticker tape** with sample OTC symbols
- **Live scheduler indicator** and schedule pills (10:30 AM / 4:00 PM / Weekly)

## Usage in your README

From the repository root:

```markdown
<p align="center">
  <img src="assets/banner.svg" alt="X OTC Top List Bot for @play_wallst" width="820"/>
</p>
```

From this `docs/` folder:

```markdown
<p align="center">
  <img src="../assets/banner.svg" alt="X OTC Top List Bot for @play_wallst" width="820"/>
</p>
```

## Sample tweet thread

Morning and evening updates post as a **3-tweet thread** from [@play_wallst](https://x.com/play_wallst):

```
Tweet 1 — Low tier (.0025–.10)
  📊 Top 5 OTC stocks on OPEN (.0025 to .10) · May 25
  $AABB - $0.0155 (+0.03%) - VOL 13.3M
  ...

Tweet 2 — High tier (.10–1.00) [reply]
  📊 Top 5 OTC stocks on OPEN (.10 to 1.00) · May 25
  $ZNOG - $0.5820 (+0.02%) - VOL 8.4M
  ...

Tweet 3 — Follow CTA [reply]
  📣 If these OTC top 5 posts help you, please follow.

  It costs real money to bring this data to X every day —
  your follow helps keep these updates coming. Thank you! 🙏
```

## Badges (static complements)

```markdown
![Python](https://img.shields.io/badge/python-3.10+-3776AB?logo=python&logoColor=white)
![X API](https://img.shields.io/badge/X%20API-official%20SDK-black?logo=x)
![Schedule](https://img.shields.io/badge/schedule-NYSE%20calendar-22c55e)
![License](https://img.shields.io/badge/license-MIT-blue)
```

## First-run setup (for new users)

The bot bootstraps itself on first `python main.py`:

1. Creates `_DATA/` and `_logs/`
2. Copies `_DATA/.env.example` → `_DATA/.env`
3. Exits with instructions until OAuth 1.0 keys are complete

See [OPERATIONS.md](OPERATIONS.md) for the full setup flow.

## Documentation index

| File | Purpose |
|------|---------|
| [`assets/banner.svg`](../assets/banner.svg) | Animated SVG source |
| [`README.md`](../README.md) | Main project README (embeds banner) |
| [`docs/ARCHITECTURE.md`](ARCHITECTURE.md) | System design |
| [`docs/OPERATIONS.md`](OPERATIONS.md) | Runbook for operators |
| [`docs/X_API_AUTHENTICATION.md`](X_API_AUTHENTICATION.md) | X API credentials |
| [`AGENTS.md`](../AGENTS.md) | AI agent guide |
| [`SECURITY.md`](../SECURITY.md) | Secret handling |

## Editing the animation

Open `assets/banner.svg` in any text editor. Animations use SVG `<animate>` (SMIL) — no JavaScript required, which keeps GitHub compatibility.

To change ticker symbols, edit the `<tspan>` text inside the ticker clip group. To adjust timing, change `dur` attributes on animate elements.

<p align="center">
  <sub>Created for <a href="https://x.com/play_wallst"><strong>@play_wallst</strong></a></sub>
</p>
