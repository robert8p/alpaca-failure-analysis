# v0.1.2 Render stability update

This release changes deployment configuration only. The analytical methodology is unchanged.

Changes:

- upgrades Streamlit from 1.48.0 to 1.59.2;
- restores an explicit Render HTTP health check at `/_stcore/health`;
- disables automatic deploys to prevent restart cascades while editing settings;
- enables Python fault-handler output;
- retains Python 3.12.11 and disables the Streamlit file watcher.

## Existing service

1. Replace the repository files with this release.
2. In Render Settings, set Health Check Path to `/_stcore/health`.
3. Set Auto-Deploy to **No**.
4. Confirm the Start Command matches `render.yaml`.
5. Select **Manual Deploy > Clear build cache & deploy** once.
6. Do not change any settings or redeploy again for ten minutes.
