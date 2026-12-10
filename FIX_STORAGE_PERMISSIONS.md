# Fix upload storage permissions

The native backend writes UUID-named PDFs under `STORAGE_PATH`. Relative paths resolve from the backend process working directory. Compose uses `/app/storage`, mounted from `backend/storage` on the host.

Create the directory and give the backend account write access. On Windows, inspect the folder permissions and confirm Docker Desktop can access the project directory when using Compose. On Linux, inspect directory ownership with `ls -ld` and give the service account access through ownership or its group. Avoid granting write access to everyone. Confirm that files can be created and deleted there using the same identity that runs the backend.

If permissions are correct, check free disk space, the active `STORAGE_PATH`, and whether the mount is read-only. Restart the service after changing its environment. [Troubleshooting](TROUBLESHOOTING.md)
