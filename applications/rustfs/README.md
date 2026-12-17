# RustFS

Store and retrieve objects using an S3 client. This single-server profile keeps data and logs on separate volumes.

Use a retained immutable Opaque Secret with RUSTFS_ACCESS_KEY and RUSTFS_SECRET_KEY. Restrict S3 port 9000 to trusted clients. The console is disabled but the chart still declares port 9001. Block that port and verify anonymous denial, signed upload and recovery.

Candidate only. Retrieve a test object by checksum. Pin the helper, disable public ingress and explain single-node risk.
