# Frequently Asked Questions (FAQ)

This document addresses common questions about the OrianeSearch application.

## General Questions

1. **What is OrianeSearch?**
   - OrianeSearch is an AI-powered search platform that utilizes advanced vector embeddings and supports complex media types.

2. **What frameworks does it use?**
   - OrianeSearch uses FastAPI for the backend, PostgreSQL for the database, Qdrant for vector storage, and AWS S3 for media storage.

## Installation and Setup

1. **How do I install OrianeSearch?**
   - OrianeSearch can be installed by cloning the repository and running `docker-compose up` from the project root directory.
   - Ensure all required environment variables are set in the `.env` file.

## API Usage

1. **How do I authenticate with the API?**
   - The API supports API Key and JWT authentication methods.
   - Include your API key in the request headers using `X-API-Key`.

## Performance

1. **How can I improve query performance?**
   - Ensure database indices are set appropriately, and adjust memory and CPU limits based on system metrics.

## Deployment

1. **What deployment options are available?**
   - OrianeSearch supports containerized deployments using Docker or Kubernetes.

2. **How do I perform a deployment rollback?**
   - Use the `rollback.sh` script with the appropriate options for deployment rollbacks.

## Troubleshooting

1. **Common Errors**
   - **Rate-limiting hits**: Ensure your API usage patterns respect the rate-limit headers.
   - **JWT Issues**: Verify token expiry and ensure tokens are generated from trusted sources.

2. **Resolution Steps**
   - **Rate-limiting**: Implement exponential backoff and retries in your client application.
   - **JWT Expiry**: Ensure your client refreshes tokens before they expire.

## Development

1. **How do I set up a local development environment?**
   - Install the requirements listed in `requirements.txt` and `docker-compose up` to launch dependencies.

## Contributing

1. **How can I contribute to OrianeSearch?**
   - Please refer to `docs/developers/contributing.md` for guidelines on contributing to the project.
   - Feel free to submit PRs and report issues on GitHub.
