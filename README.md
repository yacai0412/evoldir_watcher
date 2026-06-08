English | [中文](./README_CN.md)

# EvolDir Postdoc Watcher

Daily crawler that monitors [evoldir.net](https://evoldir.net/brian/Postdocs.html) for new postdoc job ads and sends email notifications via Gmail SMTP.

---

## Prerequisites

- Python 3.7+
- A Gmail account with [2-Step Verification](https://myaccount.google.com/security) enabled
- A [Gmail App Password](https://myaccount.google.com/apppasswords): select App → **Mail**, Device → **Other**, name it `evoldir_watcher`. You'll get a 16-character code.

---

## Step 1: Configure Credentials

```bash
git clone <repo-url>
cd evoldir-watcher
cp .env.example .env
nano .env    # fill in your Gmail address and App Password
```

Example `.env`:

```
EVOLDIR_TO_EMAIL=yourname@gmail.com
EVOLDIR_FROM_EMAIL=yourname@gmail.com
EVOLDIR_GMAIL_APP_PW=xxxxxxxxxxxxxxxx
```

`.env` is gitignored and will never be committed.

---

## Step 2: Test

```bash
python3 evoldir_watcher.py --test
```

The `--test` flag sends the 3 most recent postings to your inbox **without saving state**, so it won't affect future real runs. If you get the email, everything is configured correctly.

---

## Step 3: Set Up Daily Scheduling

Choose the section that matches your system.

### Linux Server (Ubuntu/Debian/CentOS)

Cron is usually already running on servers. Just add the crontab entry:

```bash
crontab -e
# Add the following line (runs daily at 09:00 UTC+8 / Beijing time):
0 9 * * * /bin/bash /home/yourname/evoldir-watcher/run_evoldir_watch.sh
```

Verify cron is running:

```bash
systemctl status cron     # Debian/Ubuntu
systemctl status crond    # CentOS/RHEL
```

If not, enable and start it:

```bash
sudo systemctl enable --now cron    # Debian/Ubuntu
sudo systemctl enable --now crond   # CentOS/RHEL
```

### WSL (Windows Subsystem for Linux)

WSL does not start cron by default. Start it manually (or add to `~/.bashrc` for auto-start):

```bash
sudo service cron start
```

Then add the crontab:

```bash
crontab -e
# Add:
0 9 * * * /bin/bash /home/yourname/evoldir-watcher/run_evoldir_watch.sh
```

To auto-start cron when WSL launches, append to `~/.bashrc`:

```bash
sudo service cron start 2>/dev/null
```

If you want to skip the sudo password prompt, run `sudo visudo` and add:

```
%sudo ALL=(ALL) NOPASSWD: /usr/sbin/service cron start
```

**Important:** WSL may suspend when all terminal windows are closed, preventing cron from firing. Keep at least one WSL terminal open (minimized is fine), or use [Windows Task Scheduler](#windows-without-wsl) instead.

### Windows (without WSL)

Use Windows Task Scheduler to invoke the script via WSL. Windows will wake WSL automatically when the task fires — no need to keep WSL running.

**Option A: Command line (run in WSL terminal)**

```bash
schtasks.exe /Create /TN "EvolDirWatcher" \
    /TR "wsl bash /home/yourname/evoldir-watcher/run_evoldir_watch.sh" \
    /SC DAILY /ST 09:00 /F
```

**Option B: GUI**

1. Press `Win + R`, type `taskschd.msc` to open Task Scheduler
2. Click "Create Basic Task" on the right
3. Name: `EvolDirWatcher`
4. Trigger: **Daily**, set time to `09:00`
5. Action: **Start a program**, Program: `wsl`, Arguments: `bash /home/yourname/evoldir-watcher/run_evoldir_watch.sh`
6. Finish

---

## How It Works

```
Daily at 09:00
    → Fetch evoldir.net
    → Extract all ad links, compare against local cache
    → New postings?
        ├── Yes → Extract PI name & preview → Send HTML email → Update cache
        └── No  → Exit silently, no email
```

---

## File Structure

```
evoldir-watcher/
├── evoldir_watcher.py      # Main script
├── run_evoldir_watch.sh    # Cron wrapper (loads .env)
├── .env.example            # Credential template (safe to commit)
├── .env                    # Your real credentials (gitignored)
├── .gitignore
├── README.md               # English docs (this file)
└── README_CN.md            # Chinese docs
```

Cache and logs live under `~/.cache/evoldir_watcher/`:

```
~/.cache/evoldir_watcher/
├── seen_links.json    # Ad links already notified
└── cron.log           # Runtime log
```

---

## FAQ

**Q: I didn't get any email.**
A: Check `~/.cache/evoldir_watcher/cron.log`. Common causes: (1) cron is not running, (2) App Password is wrong in `.env`, (3) there are genuinely no new postings — the script only sends email when new ads are detected.

**Q: Email went to spam.**
A: Since the sender and recipient are the same Gmail address, this is rare. Mark it as "not spam" if it happens.

**Q: How do I reset the cache (e.g., moved to a new machine)?**
A: Delete `~/.cache/evoldir_watcher/seen_links.json`. The next run will reinitialize the cache. Note that this will send ALL current postings as "new" in the next email.
