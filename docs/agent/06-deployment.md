# 06. Deployment

## Settings and secrets
| Name | Purpose |
|---|---|
| `ANTHROPIC_API_KEY` | Calls Claude |
| `APP_ACCESS_CODE` | Unlocks the chat |
| `DAILY_LIMIT` | Questions allowed per day |

**Never commit real values.** Locally they go in `.env`, which `.gitignore` excludes.

`.env` format:
```
ANTHROPIC_API_KEY=your-key
APP_ACCESS_CODE=your-access-code
DAILY_LIMIT=20
```

Streamlit Secrets format (TOML, with quotes):
```toml
ANTHROPIC_API_KEY = "your-key"
APP_ACCESS_CODE = "your-access-code"
DAILY_LIMIT = "20"
```

## Run locally
From the repo root:
```bash
conda activate zaed_sessions_11
python -m pip install -r requirements.txt
python -m streamlit run src/api.py
```

## Streamlit Community Cloud
| Setting | Value |
|---|---|
| Repository | `Heroes23/PubMed-Research-Agent` |
| Branch | `main` |
| Main file | `src/api.py` |
| URL | https://pubmedresearchagent01.streamlit.app/ |

- `requirements.txt` must be on GitHub, so the packages get installed.
- Find secrets at share.streamlit.io: the menu next to the app, then Settings, then Secrets.
- After changing secrets, reboot the app if it still uses old values.

## Update the live app
```bash
git add <changed files>
git commit -m "Describe the change"
git push
```

## Note
Free apps can go to sleep after a period without traffic. Check Streamlit's current terms.

`requirements.txt` has no version numbers, so a later rebuild can install newer releases. Pinning versions is a next step.
