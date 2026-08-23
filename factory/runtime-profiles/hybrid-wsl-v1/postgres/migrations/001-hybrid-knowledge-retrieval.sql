-- Additive retrieval schema. Existing source, chunk, citation, and embedding artifacts remain valid.
CREATE TABLE IF NOT EXISTS knowledge_chunk_sets (
	chunk_set_id text PRIMARY KEY CHECK (chunk_set_id ~ '^[a-z][a-z0-9-]*$'),
	source_id text NOT NULL REFERENCES knowledge_sources(source_id) ON DELETE RESTRICT,
	source_content_sha256 character(64) NOT NULL CHECK (source_content_sha256 ~ '^[a-f0-9]{64}$'),
	chunking_strategy_id text NOT NULL,
	parent_chunk_set_id text REFERENCES knowledge_chunk_sets(chunk_set_id) ON DELETE RESTRICT,
	status text NOT NULL DEFAULT 'candidate' CHECK (status IN ('candidate', 'evaluated', 'active', 'retired')),
	created_at timestamptz NOT NULL,
	UNIQUE (source_id, source_content_sha256, chunking_strategy_id)
);

CREATE TABLE IF NOT EXISTS knowledge_chunk_set_members (
	chunk_set_id text NOT NULL REFERENCES knowledge_chunk_sets(chunk_set_id) ON DELETE CASCADE,
	chunk_id text NOT NULL REFERENCES knowledge_chunks(chunk_id) ON DELETE RESTRICT,
	parent_chunk_id text REFERENCES knowledge_chunks(chunk_id) ON DELETE RESTRICT,
	PRIMARY KEY (chunk_set_id, chunk_id)
);

CREATE TABLE IF NOT EXISTS knowledge_embedding_models (
	model_key text PRIMARY KEY CHECK (model_key ~ '^[a-z][a-z0-9-]*$'),
	model_ref text NOT NULL,
	model_revision text NOT NULL,
	dimensions integer NOT NULL CHECK (dimensions > 0),
	normalized boolean NOT NULL,
	created_at timestamptz NOT NULL DEFAULT now(),
	UNIQUE (model_ref, model_revision, dimensions, normalized)
);

CREATE TABLE IF NOT EXISTS knowledge_chunk_embeddings (
	chunk_set_id text NOT NULL,
	chunk_id text NOT NULL,
	model_key text NOT NULL REFERENCES knowledge_embedding_models(model_key) ON DELETE RESTRICT,
	embedding vector NOT NULL,
	artifact_sha256 character(64) NOT NULL CHECK (artifact_sha256 ~ '^[a-f0-9]{64}$'),
	created_at timestamptz NOT NULL,
	PRIMARY KEY (chunk_set_id, chunk_id, model_key),
	FOREIGN KEY (chunk_set_id, chunk_id)
		REFERENCES knowledge_chunk_set_members(chunk_set_id, chunk_id) ON DELETE CASCADE,
	CHECK (vector_dims(embedding) > 0)
);

-- bge-m3 uses 1024 dimensions. Other dimensions remain storable and require their own reviewed index.
CREATE INDEX IF NOT EXISTS ix_knowledge_chunk_embeddings_bge_m3_hnsw
	ON knowledge_chunk_embeddings
	USING hnsw ((embedding::vector(1024)) vector_cosine_ops)
	WHERE vector_dims(embedding) = 1024;

CREATE INDEX IF NOT EXISTS ix_knowledge_chunks_lexical
	ON knowledge_chunks USING gin (to_tsvector('simple', chunk_text));

CREATE TABLE IF NOT EXISTS knowledge_source_freshness (
	source_id text PRIMARY KEY REFERENCES knowledge_sources(source_id) ON DELETE CASCADE,
	temporal_class text NOT NULL DEFAULT 'durable'
		CHECK (temporal_class IN ('durable', 'version-sensitive', 'security-sensitive', 'regulatory')),
	canonical_url text,
	applicable_version text,
	valid_from timestamptz,
	valid_until timestamptz,
	last_checked_at timestamptz,
	next_refresh_at timestamptz,
	supersedes_source_id text REFERENCES knowledge_sources(source_id) ON DELETE RESTRICT,
	CHECK (valid_until IS NULL OR valid_from IS NULL OR valid_until > valid_from)
);

CREATE TABLE IF NOT EXISTS knowledge_retrieval_runs (
	retrieval_run_id text PRIMARY KEY CHECK (retrieval_run_id ~ '^[a-z][a-z0-9-]*$'),
	query_sha256 character(64) NOT NULL CHECK (query_sha256 ~ '^[a-f0-9]{64}$'),
	query_text text,
	model_key text NOT NULL REFERENCES knowledge_embedding_models(model_key) ON DELETE RESTRICT,
	classification_ceiling text NOT NULL
		CHECK (classification_ceiling IN ('public', 'internal', 'confidential', 'restricted')),
	lexical_limit integer NOT NULL CHECK (lexical_limit > 0),
	vector_limit integer NOT NULL CHECK (vector_limit > 0),
	result_limit integer NOT NULL CHECK (result_limit > 0),
	created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS knowledge_retrieval_results (
	retrieval_run_id text NOT NULL REFERENCES knowledge_retrieval_runs(retrieval_run_id) ON DELETE CASCADE,
	chunk_id text NOT NULL REFERENCES knowledge_chunks(chunk_id) ON DELETE RESTRICT,
	final_rank integer NOT NULL CHECK (final_rank > 0),
	rrf_score double precision NOT NULL CHECK (rrf_score >= 0),
	lexical_rank integer CHECK (lexical_rank > 0),
	vector_rank integer CHECK (vector_rank > 0),
	PRIMARY KEY (retrieval_run_id, chunk_id),
	UNIQUE (retrieval_run_id, final_rank)
);

CREATE INDEX IF NOT EXISTS ix_knowledge_retrieval_results_chunk
	ON knowledge_retrieval_results (chunk_id, retrieval_run_id);

CREATE TABLE IF NOT EXISTS knowledge_retrieval_evaluations (
	evaluation_id text PRIMARY KEY CHECK (evaluation_id ~ '^[a-z][a-z0-9-]*$'),
	model_key text NOT NULL REFERENCES knowledge_embedding_models(model_key) ON DELETE RESTRICT,
	corpus_sha256 character(64) NOT NULL CHECK (corpus_sha256 ~ '^[a-f0-9]{64}$'),
	case_count integer NOT NULL CHECK (case_count > 0),
	recall_at_k double precision NOT NULL CHECK (recall_at_k BETWEEN 0 AND 1),
	mrr_at_k double precision NOT NULL CHECK (mrr_at_k BETWEEN 0 AND 1),
	minimum_recall double precision NOT NULL CHECK (minimum_recall BETWEEN 0 AND 1),
	minimum_mrr double precision NOT NULL CHECK (minimum_mrr BETWEEN 0 AND 1),
	passed boolean NOT NULL,
	results jsonb NOT NULL CHECK (jsonb_typeof(results) = 'array'),
	created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_knowledge_retrieval_evaluations_model_passed
	ON knowledge_retrieval_evaluations (model_key, passed, created_at DESC);

CREATE TABLE IF NOT EXISTS knowledge_retrieval_evaluation_sets (
	evaluation_id text NOT NULL REFERENCES knowledge_retrieval_evaluations(evaluation_id) ON DELETE CASCADE,
	chunk_set_id text NOT NULL REFERENCES knowledge_chunk_sets(chunk_set_id) ON DELETE RESTRICT,
	PRIMARY KEY (evaluation_id, chunk_set_id)
);

-- Preserve the algorithm identity so a ranking change requires new evaluation evidence.
ALTER TABLE knowledge_retrieval_runs
	ADD COLUMN IF NOT EXISTS retrieval_strategy_id text NOT NULL DEFAULT 'legacy-unversioned';
ALTER TABLE knowledge_retrieval_evaluations
	ADD COLUMN IF NOT EXISTS retrieval_strategy_id text NOT NULL DEFAULT 'legacy-unversioned';
