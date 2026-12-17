# Valkey

Store and retrieve keys on a private Valkey server. This profile keeps an append-only log on a dedicated volume.

Requires a retained immutable Opaque Secret containing only the default key. Use a random hexadecimal password. Plain TCP is restricted to trusted networks. Verify authenticated PING, GET and SET under desk:*, denial outside that prefix and recovery on a separate volume.

Candidate only. Set and retrieve a key privately. Explain cache and persistent modes.
