# Claude skills pack

Skills for Claude Code, picked by [Rufat Mirza](https://rufatmirza.com). You type the command, Claude does the rest.

| Type this | What you get |
|---|---|
| `/grill-me` | Claude asks you every open question before it starts building |
| `/wait-what` | The last answer again, short and in plain words |
| `/reel <link>` | Claude watches a Reel, TikTok, Short or video file |
| `/disk-cleaner` | What fills up your Mac, and a safe way to clean it |
| `/imagine` | Ten design studios suggest bold ideas for your app |
| `/security-audit` | Your app or site checked against 18 security points |
| `/two-desk-review` | Did the code do what you asked, and is it built well? |
| `/replica-recon <app>` | First of 11 steps to build your own version of an app |

**Start with `/grill-me`.** It is the one I use most.

## Install

You need a Mac and [Claude Code](https://claude.com/claude-code).

1. Paste this in Terminal:

   ```bash
   git clone https://github.com/rufatmirza/claude-skills-pack.git ~/claude-skills-pack && ~/claude-skills-pack/install.sh
   ```

2. Start a new Claude Code session and type `/grill-me`.

The installer never replaces a skill you already have. If your Mac asks to install the command line developer tools, say yes and paste the line again.

**On Windows?** The installer, `/disk-cleaner`, `/imagine` and `/reel` are made for a Mac. Copy the other folders from `skills` into `.claude\skills` in your user folder.

## Update

```bash
~/claude-skills-pack/install.sh --update
```

## Good to know

- **`/imagine` uses a lot of your Claude plan.** Even a short run takes about 1.5 hours.
- **`/reel` needs a few free tools** and a 1.6 GB speech model. Claude offers to install them the first time. If a video needs a login, it uses your browser's Instagram cookies.
- **`/disk-cleaner` deletes nothing** until you pick it.
- **`/security-audit`** is for your own projects only.

## Remove

```bash
~/claude-skills-pack/install.sh --remove
```

## Who made what

- `grill-me`, `wait-what` and `two-desk-review` are adapted from [Matt Pocock's skills](https://github.com/mattpocock/skills) (MIT, see [THIRD_PARTY.md](THIRD_PARTY.md)).
- The `replica-*` skills are by [Jake Schincariol](https://github.com/Jakeschincariol/replica-skill) (MIT). The installer downloads them from there.
- `reel`, `disk-cleaner`, `security-audit` and [`imagine`](https://github.com/rufatmirza/imagine-skill) are by Rufat Mirza.

Rufat's skills in this repo are free to use under the [MIT licence](LICENSE).
