export type ResearchBudget = {
  max_iterations: number;
  max_tasks: number;
  max_retries_per_task: number;
  max_duration_seconds: number;
  max_tokens: number;
};

export type ResearchCreatePayload = {
  query: string;
  industry?: string;
  geography?: string;
  time_horizon?: string;
  objectives?: string[];
  competitors?: string[];
};

export type ResearchSpecification = {
  id: string;
  research_type: string;
  industry: string;
  geography: string;
  time_horizon: string;
  decision: string;
  objectives: string[];
  target_competitors: string[];
  analytical_methods: string[];
  recommended_source_types: string[];
  required_information: string[];
  reasoning_summary: string;
  extraction_mode: string;
  created_at: string;
};

export type ResearchIteration = {
  id: string;
  iteration_number: number;
  trigger_reason: string;
  status: string;
  gaps_identified_count: number;
  tasks_created_count: number;
  started_at: string;
  completed_at: string | null;
};

export type ResearchTaskItem = {
  id: string;
  iteration_id: string;
  objective: string;
  title: string;
  description: string;
  task_type: string;
  search_queries: string[];
  target_source_types: string[];
  priority: number;
  status: string;
  attempt_count: number;
  max_attempts: number;
  error_message: string | null;
  created_at: string;
};

export type ResearchStateEvent = {
  id: string;
  from_state: string | null;
  to_state: string;
  actor: string;
  event_type: string;
  message: string;
  created_at: string;
};

export type ResearchSessionDetail = {
  id: string;
  query: string;
  state: string;
  completion_score: number;
  overall_confidence: number;
  current_iteration: number;
  budget: ResearchBudget;
  tokens_used: number;
  mock_mode: boolean;
  error_message: string | null;
  created_at: string;
  updated_at: string;
  specification: ResearchSpecification | null;
  iterations: ResearchIteration[];
  tasks: ResearchTaskItem[];
  state_events: ResearchStateEvent[];
};

export type ResearchSessionSummary = {
  id: string;
  query: string;
  state: string;
  industry: string | null;
  geography: string | null;
  time_horizon: string | null;
  task_count: number;
  current_iteration: number;
  completion_score: number;
  created_at: string;
  updated_at: string;
};

export type ResearchStatusDetail = {
  session_id: string;
  state: string;
  allowed_next_states: string[];
  completion_score: number;
  overall_confidence: number;
  current_iteration: number;
  budget: ResearchBudget;
  tokens_used: number;
  task_counts_by_status: Record<string, number>;
  total_tasks: number;
  mock_mode: boolean;
  updated_at: string;
};

export type AcquireSignalsResponse = {
  session_id: string;
  state: string;
  tasks_attempted: number;
  tasks_completed: number;
  sources_saved: number;
  duplicates_skipped: number;
  failed_attempts: number;
  completion_score: number;
  mock_mode: boolean;
};

export type SourceDocumentSummary = {
  id: string;
  research_task_id: string;
  raw_content_hash: string;
  cleaned_excerpt: string;
  word_count: number;
  content_format: string;
  is_mock: boolean;
  is_duplicate: boolean;
  duplicate_of_document_id: string | null;
  retrieved_at: string;
};

export type SourceRecordItem = {
  id: string;
  canonical_url: string;
  raw_url: string;
  domain: string;
  title: string;
  source_type: string;
  publisher: string | null;
  author: string | null;
  published_at: string | null;
  retrieved_at: string;
  credibility_score: number;
  credibility_metadata: Record<string, unknown>;
  is_mock: boolean;
  status: string;
  documents: SourceDocumentSummary[];
};

export type AcquisitionAttemptItem = {
  id: string;
  research_task_id: string;
  adapter_name: string;
  query: string;
  strategy: string;
  status: string;
  results_fetched: number;
  sources_saved: number;
  duplicates_skipped: number;
  error_message: string | null;
  created_at: string;
};

export type SessionSourcesResponse = {
  session_id: string;
  total_sources: number;
  mock_sources: number;
  live_sources: number;
  limit: number;
  offset: number;
  items: SourceRecordItem[];
  attempts: AcquisitionAttemptItem[];
};

export type BuildKnowledgeResponse = {
  session_id: string;
  state: string;
  documents_processed: number;
  evidence_created: number;
  claims_extracted: number;
  entities_created: number;
  relationships_created: number;
  signals_detected: number;
  vector_chunks_indexed: number;
  graph_backend: string;
  vector_backend: string;
};

export type ClaimEvidenceItem = {
  evidence_id: string;
  source_id: string;
  source_url: string;
  source_title: string;
  is_mock: boolean;
  stance: string;
  excerpt: string;
  quality_score: number;
};

export type ClaimItem = {
  id: string;
  metric_key: string;
  claim_text: string;
  numeric_value: number | null;
  unit: string | null;
  period: string | null;
  scope_definition: string | null;
  claim_kind: string;
  verification_status: string;
  confidence_score: number;
  independent_source_count: number;
  contradiction_count: number;
  evidence: ClaimEvidenceItem[];
  created_at: string;
};

export type SessionClaimsResponse = {
  session_id: string;
  total: number;
  limit: number;
  offset: number;
  items: ClaimItem[];
};

export type GraphNodeItem = {
  id: string;
  canonical_name: string;
  entity_type: string;
  mention_count: number;
  attributes: Record<string, unknown>;
};

export type GraphEdgeItem = {
  id: string;
  source_entity_id: string;
  source_name: string;
  target_entity_id: string;
  target_name: string;
  relation_type: string;
  confidence: number;
};

export type KnowledgeGraphSnapshot = {
  session_id: string;
  backend: string;
  node_count: number;
  edge_count: number;
  nodes: GraphNodeItem[];
  edges: GraphEdgeItem[];
};

export type MarketSignalItem = {
  id: string;
  source_document_id: string;
  signal_type: string;
  topic: string;
  summary: string;
  sentiment: string;
  signal_strength: number;
  detected_at: string;
};

export type SessionSignalsResponse = {
  session_id: string;
  total: number;
  items: MarketSignalItem[];
};

export type SemanticSearchHit = {
  chunk_id: string;
  session_id: string;
  chunk_type: string;
  score: number;
  text_content: string;
  metadata: Record<string, unknown>;
};

export type SemanticSearchResponse = {
  query: string;
  session_id: string | null;
  backend: string;
  total_hits: number;
  hits: SemanticSearchHit[];
};

export type MarketMetricItem = {
  id: string;
  metric_name: string;
  segment: string;
  geography: string;
  period: string;
  value: number;
  unit: string;
  is_estimated: boolean;
  methodology: string;
  confidence_score: number;
  source_evidence_ids: string[];
  created_at: string;
};

export type TrendItem = {
  id: string;
  name: string;
  description: string;
  stage: string;
  mention_frequency: number;
  growth_rate: number | null;
  source_diversity: number;
  evidence_strength: number;
  supporting_evidence_ids: string[];
  created_at: string;
};

export type ForecastPoint = {
  year: number;
  predicted_value: number;
  lower_bound: number;
  upper_bound: number;
  unit: string;
};

export type ForecastAssessment = {
  forecast_available: boolean;
  reason: string;
  r_squared: number | null;
  slope_per_year: number | null;
  points: ForecastPoint[];
};

export type ConfidenceSummary = {
  overall_confidence: number;
  total_claims: number;
  verified_claims: number;
  conflicting_claims: number;
  unsupported_claims: number;
};

export type SessionAnalyticsResponse = {
  session_id: string;
  state: string;
  overall_confidence: number;
  confidence_summary: ConfidenceSummary;
  metrics: MarketMetricItem[];
  trends: TrendItem[];
  forecast: ForecastAssessment;
  segments_detected: string[];
};

export type CompetitorProfileItem = {
  id: string;
  entity_id: string | null;
  name: string;
  positioning: string;
  pricing_summary: string;
  funding_summary: string;
  market_presence_score: number;
  strengths: string[];
  weaknesses: string[];
  products: string[];
  supporting_evidence_ids: string[];
  created_at: string;
};

export type SessionCompetitorsResponse = {
  session_id: string;
  total: number;
  items: CompetitorProfileItem[];
};

export type InsightItem = {
  id: string;
  title: string;
  description: string;
  category: string;
  impact: string;
  confidence: number;
  time_horizon: string;
  relevance: string;
  supporting_evidence_ids: string[];
  created_at: string;
};

export type SessionInsightsResponse = {
  session_id: string;
  total: number;
  items: InsightItem[];
};

export type RecalculateIntelligenceResponse = {
  session_id: string;
  state: string;
  confidence_summary: ConfidenceSummary;
  metrics_computed: number;
  trends_discovered: number;
  competitors_profiled: number;
  insights_discovered: number;
  forecast: ForecastAssessment;
};

export type ResearchGapItem = {
  gap_id: string;
  gap_type: string;
  objective: string;
  title: string;
  description: string;
  severity: string;
  decision_criticality: number;
  estimated_cost: number;
  priority_score: number;
  recommended_action: string;
  target_query: string;
};

export type StateEvaluationReport = {
  objective_coverage_ratio: number;
  overall_confidence: number;
  source_diversity_count: number;
  outdated_evidence_count: number;
  unresolved_conflicts_count: number;
  unsupported_claims_count: number;
  pending_tasks_count: number;
  gaps: ResearchGapItem[];
  should_stop: boolean;
  stop_reason: string | null;
  next_action: string;
};

export type SessionEvaluationResponse = {
  session_id: string;
  state: string;
  current_iteration: number;
  total_tasks: number;
  budget: ResearchBudget;
  evaluation: StateEvaluationReport;
};

export type LoopCycleRecord = {
  cycle: number;
  action_taken: string;
  iteration_number: number;
  followup_tasks_created: number;
  tasks_executed: number;
  sources_saved: number;
  claims_extracted: number;
  overall_confidence: number;
  completion_score: number;
};

export type ContinueResearchResponse = {
  session_id: string;
  state: string;
  cycles_executed: number;
  stopped: boolean;
  stop_reason: string | null;
  current_iteration: number;
  total_tasks: number;
  overall_confidence: number;
  completion_score: number;
  cycles: LoopCycleRecord[];
  remaining_gaps: ResearchGapItem[];
};

export type OpportunityItem = {
  id: string;
  title: string;
  description: string;
  overall_score: number;
  demand_score: number;
  growth_score: number;
  competition_intensity: number;
  entry_barrier_score: number;
  regulatory_score: number;
  technology_readiness: number;
  profitability_potential: number;
  confidence: number;
  is_data_limited: boolean;
  score_explanation: string;
  supporting_evidence_ids: string[];
  created_at: string;
};

export type RiskItem = {
  id: string;
  title: string;
  category: string;
  severity: string;
  likelihood: string;
  description: string;
  mitigation: string;
  supporting_evidence_ids: string[];
  created_at: string;
};

export type RecommendationItem = {
  id: string;
  priority: number;
  title: string;
  recommended_strategy: string;
  rationale: string;
  expected_benefits: string;
  risks: string;
  required_resources: string;
  time_horizon: string;
  alternative_strategies: string[];
  confidence: number;
  supporting_evidence_ids: string[];
  created_at: string;
};

export type ScenarioItem = {
  id: string;
  scenario_type: string;
  title: string;
  narrative: string;
  assumptions: string[];
  projected_metrics: Record<string, unknown>;
  confidence: number;
  created_at: string;
};

export type SynthesizeDecisionsResponse = {
  session_id: string;
  state: string;
  opportunities_created: number;
  risks_created: number;
  recommendations_created: number;
  scenarios_created: number;
  is_data_limited: boolean;
};

export type SessionOpportunitiesResponse = {
  session_id: string;
  total_opportunities: number;
  total_risks: number;
  opportunities: OpportunityItem[];
  risks: RiskItem[];
};

export type SessionRecommendationsResponse = {
  session_id: string;
  total_recommendations: number;
  total_scenarios: number;
  recommendations: RecommendationItem[];
  scenarios: ScenarioItem[];
};

export type ChartDataPoint = {
  name: string;
  value: number;
  category?: string | null;
};

export type DashboardOverviewResponse = {
  session_id: string;
  query: string;
  state: string;
  industry: string;
  geography: string;
  time_horizon: string;
  decision: string;
  sources_count: number;
  live_sources_count: number;
  mock_sources_count: number;
  total_claims_count: number;
  verified_claims_count: number;
  conflicting_claims_count: number;
  unsupported_claims_count: number;
  insights_count: number;
  opportunities_count: number;
  risks_count: number;
  competitors_count: number;
  recommendations_count: number;
  scenarios_count: number;
  graph_nodes_count: number;
  graph_edges_count: number;
  evidence_confidence: number;
  completion_score: number;
  current_iteration: number;
  max_iterations: number;
  mock_mode: boolean;
  claim_status_distribution: ChartDataPoint[];
  source_type_distribution: ChartDataPoint[];
  trend_stage_distribution: ChartDataPoint[];
  competitor_presence_series: ChartDataPoint[];
  opportunity_factor_series: ChartDataPoint[];
};

export type CitedSourceReference = {
  source_id: string;
  title: string;
  url: string;
  source_type: string;
  credibility_score: number;
  is_mock: boolean;
};

export type SessionFollowUpResponse = {
  session_id: string;
  question: string;
  answer: string;
  confidence: number;
  is_data_limited: boolean;
  cited_sources: CitedSourceReference[];
  matched_claims: string[];
  matched_insights: string[];
};

export type ReportRecordItem = {
  id: string;
  session_id: string;
  format: "docx" | "pdf" | string;
  title: string;
  section_count: number;
  evidence_count: number;
  source_count: number;
  overall_confidence: number;
  is_data_limited: boolean;
  file_size_bytes: number;
  created_at: string;
};

export type SessionReportsResponse = {
  session_id: string;
  total: number;
  items: ReportRecordItem[];
};
