# EMQX

Exchange MQTT messages between home devices on a trusted network. A single broker stores retained messages on a dedicated volume.

Use one node and a new settings volume. Require a dedicated tokenless emqx-private account and two immutable Secrets. Separate dashboard credentials and the random node cookie from the MQTT bootstrap file. Supply users.csv with user_id,password,is_superuser columns and no administrator privilege. Isolate clients to TCP 1883. Block all other ports. Plaintext MQTT requires a trusted network. Test retained messaging after restart.

Candidate only. Exchange authenticated MQTT messages. Review single-node licensing, TCP exposure and persistence.
