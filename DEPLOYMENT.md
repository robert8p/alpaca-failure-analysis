# Simple Render deployment

This is a separate analysis app. Do not replace or stop the live scanner.

1. Create a new empty GitHub repository, for example `alpaca-failure-analysis`.
2. Upload all files from this package to the repository root.
3. In Render, select **New → Blueprint**.
4. Connect the new repository.
5. Render will detect `render.yaml` and create one web service.
6. Select **Apply** and wait for deployment to finish.
7. Open the Render URL. The current CSV is bundled, so the dashboard should load immediately.
8. For each new scanner export, use **Upload signal-history CSV** in the sidebar.

No Alpaca or Supabase credentials are required for this version because it analyses exported CSV files only.


## Render stability settings for v0.1.2

- Health Check Path: `/_stcore/health`
- Auto-Deploy: Off
- Start Command: `streamlit run app.py --server.address 0.0.0.0 --server.port $PORT --server.headless true --server.fileWatcherType none --browser.gatherUsageStats false`
- After changing settings, use one **Clear build cache & deploy**, then leave the service untouched for ten minutes.
