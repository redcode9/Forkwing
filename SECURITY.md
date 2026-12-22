# Security

The lead agent owns authorization, tools, integration and final review. Treat runtime inputs and worker outputs as untrusted claims. Verify evidence independently. The simulator does not enforce workspace isolation or host billing, and it has no OS lock or transactional multi-file rollback. Never run untrusted code through it.

Treat local catalog responses as untrusted data. Model IDs may contain local paths. Inspect only trusted loopback services and keep catalog output out of transcripts.

Keep credentials, checkpoint data and private logs out of shared artifacts. Simulator logs are private temporary JSONL files; identifiers are hashed and summaries omitted. Do not publish logs or include credentials in issues. Report suspected security problems privately to the project maintainer; no public disclosure contact is designated.
