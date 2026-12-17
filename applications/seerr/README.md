# Seerr

Find movies and shows and request additions to a home media library.

Install the official OCI chart through the built-in K3s Helm controller. Use a dedicated settings claim mounted at `/app/config` and the private HTTP service on port 80. Connect a media server and approve a test request after setup.

The chart's optional Helm connection test uses an unpinned image. The Marketplace verifies the full chart and probes the application's public settings endpoint without running `helm test`. Back up the settings volume before changing versions.
