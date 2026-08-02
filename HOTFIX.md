# v0.1.1 stability hotfix

This release addresses the Render restart/browser asset loop seen in v0.1.0.

Changes:

- pins Render to Python 3.12.11 instead of the moving platform default;
- disables Streamlit's production file watcher;
- disables usage-statistics collection;
- removes the optional Render HTTP health check, while retaining Render's normal port binding checks;
- removes the pandas chained-assignment compatibility warning;
- leaves all analytical rules and outputs unchanged.

## Upgrade

Replace all files in the existing GitHub repository with this release and commit them. Render should redeploy automatically. Use **Clear build cache & deploy** once after committing.
