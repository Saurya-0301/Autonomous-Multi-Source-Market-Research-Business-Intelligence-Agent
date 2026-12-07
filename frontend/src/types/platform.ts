export type IntegrationFlags = {
  database: boolean;
  gemini: boolean;
  tavily: boolean;
  redis: boolean;
  neo4j: boolean;
  qdrant: boolean;
  api_auth: boolean;
};

export type ReadinessStatus = {
  status: "ready" | "degraded";
  service: string;
  environment: string;
  version: string;
  database_backend: string;
  database_connected: boolean;
  mock_mode: boolean;
  integrations: IntegrationFlags;
};

