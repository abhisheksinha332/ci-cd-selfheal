# Self-healing workflow

1. Detect a failed run through polling or webhook.
2. Retrieve timeline records and relevant logs.
3. Sanitize credentials and sensitive values.
4. Analyze the failure with Groq.
5. Evaluate the recovery policy.
6. Require manual approval.
7. Submit an authorized Azure DevOps recovery operation.
8. Verify the resulting run.

Initial live support is limited to explicitly approved pipeline retries. Automatic production recovery is disabled. No code merges, secret rotation, infrastructure deletion, or arbitrary commands are permitted.
