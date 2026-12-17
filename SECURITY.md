# Security

Veridian demonstrates a fictional legal workflow. Its documents are bundled with the application and its User and Admin controls switch roles within a browser session. Keep real client records outside this project.

Live questions require explicit operator configuration, an OpenAI API key, and a server launch bound to `127.0.0.1`. Keep that live instance on your own computer and avoid exposing it through a reverse proxy or tunnel. Deploy the public guided demo with live settings unset. Store secrets in the ignored `.streamlit/secrets.toml` file or the process environment.

The local live agent receives only the question, relevant demo conversation context and tools scoped to the bundled Atlas documents and fictional consent. There are no upload, shell, URL-fetching or transaction tools. The application verifies exact evidence quotations server-side and disables OpenAI Agents SDK tracing and response storage. Review retrieved evidence yourself before relying on a conclusion.

The daily request cap is shared by the local server process and resets at UTC midnight or when the process restarts. Failed calls can consume a reservation. A single run also has turn, tool, estimated token and time bounds. API calls go to OpenAI and can incur charges.

