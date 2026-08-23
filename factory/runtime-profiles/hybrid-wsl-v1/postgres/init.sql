CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS knowledge_sources (
	source_id text PRIMARY KEY CHECK (source_id ~ '^[a-z][a-z0-9-]*$'),
	source_type text NOT NULL CHECK (source_type IN ('book', 'article', 'standard', 'documentation', 'paper', 'other')),
	title text NOT NULL CHECK (length(btrim(title)) > 0),
	authors jsonb NOT NULL CHECK (jsonb_typeof(authors) = 'array' AND jsonb_array_length(authors) > 0),
	edition text,
	isbn text,
	publisher text,
	publication_year integer CHECK (publication_year BETWEEN 1000 AND 9999),
	language text NOT NULL,
	content_sha256 character(64) NOT NULL UNIQUE CHECK (content_sha256 ~ '^[a-f0-9]{64}$'),
	source_revision text NOT NULL,
	acquired_at timestamptz NOT NULL,
	extraction_method text NOT NULL CHECK (extraction_method IN ('native-text', 'ocr', 'publisher-export', 'manual', 'other')),
	provenance_reference text,
	rights_status text NOT NULL CHECK (rights_status IN ('owner-authorized', 'licensed', 'public-domain', 'permission-granted', 'unknown')),
	rights_reference text NOT NULL,
	allow_embedding boolean NOT NULL,
	allow_derived_notes boolean NOT NULL,
	allow_quotation boolean NOT NULL,
	classification text NOT NULL CHECK (classification IN ('public', 'internal', 'confidential', 'restricted')),
	processing_policy text NOT NULL CHECK (processing_policy IN ('local-only', 'metadata-only-cloud', 'redacted-cloud', 'approved-cloud')),
	retention_days integer NOT NULL CHECK (retention_days BETWEEN 0 AND 3650),
	chunking_strategy_id text NOT NULL,
	embedding_model_ref text NOT NULL,
	ingested_at timestamptz NOT NULL DEFAULT now(),
	CHECK (
		rights_status <> 'unknown'
		OR (NOT allow_embedding AND NOT allow_derived_notes AND NOT allow_quotation)
	)
);

CREATE TABLE IF NOT EXISTS knowledge_chunks (
	chunk_id text PRIMARY KEY CHECK (chunk_id ~ '^[a-z][a-z0-9-]*$'),
	source_id text NOT NULL REFERENCES knowledge_sources(source_id) ON DELETE CASCADE,
	source_content_sha256 character(64) NOT NULL CHECK (source_content_sha256 ~ '^[a-f0-9]{64}$'),
	ordinal integer NOT NULL CHECK (ordinal >= 0),
	chunk_text text NOT NULL CHECK (length(btrim(chunk_text)) > 0),
	text_sha256 character(64) NOT NULL CHECK (text_sha256 ~ '^[a-f0-9]{64}$'),
	token_count integer CHECK (token_count > 0),
	location_type text NOT NULL CHECK (location_type IN ('paged', 'structural', 'web')),
	pdf_page_start integer CHECK (pdf_page_start > 0),
	pdf_page_end integer CHECK (pdf_page_end > 0),
	printed_page_start text,
	printed_page_end text,
	printed_page_source text CHECK (printed_page_source IN ('pdf-page-label', 'text-detected', 'manually-verified', 'unresolved')),
	chapter text,
	section_path jsonb CHECK (section_path IS NULL OR jsonb_typeof(section_path) = 'array'),
	paragraph_start integer CHECK (paragraph_start > 0),
	paragraph_end integer CHECK (paragraph_end > 0),
	paragraph_label text,
	character_start integer CHECK (character_start >= 0),
	character_end integer CHECK (character_end > 0),
	uri_fragment text,
	embedding_model_ref text,
	embedding_dimensions integer CHECK (embedding_dimensions > 0),
	embedding vector,
	created_at timestamptz NOT NULL DEFAULT now(),
	UNIQUE (source_id, ordinal),
	CHECK (pdf_page_end IS NULL OR pdf_page_start IS NOT NULL),
	CHECK (paragraph_end IS NULL OR paragraph_start IS NOT NULL),
	CHECK (character_end IS NULL OR character_start IS NOT NULL),
	CHECK (
		location_type <> 'paged'
		OR (
			pdf_page_start IS NOT NULL
			AND printed_page_start IS NOT NULL
			AND printed_page_source IS NOT NULL
			AND paragraph_start IS NOT NULL
		)
	),
	CHECK (
		embedding IS NULL
		OR (
			embedding_model_ref IS NOT NULL
			AND embedding_dimensions IS NOT NULL
			AND vector_dims(embedding) = embedding_dimensions
		)
	)
);

CREATE INDEX IF NOT EXISTS ix_knowledge_chunks_source_ordinal
	ON knowledge_chunks (source_id, ordinal);

CREATE INDEX IF NOT EXISTS ix_knowledge_chunks_text_sha256
	ON knowledge_chunks (text_sha256);

CREATE TABLE IF NOT EXISTS knowledge_citations (
	citation_id text PRIMARY KEY CHECK (citation_id ~ '^[a-z][a-z0-9-]*$'),
	source_id text NOT NULL REFERENCES knowledge_sources(source_id) ON DELETE RESTRICT,
	chunk_id text NOT NULL REFERENCES knowledge_chunks(chunk_id) ON DELETE RESTRICT,
	source_content_sha256 character(64) NOT NULL CHECK (source_content_sha256 ~ '^[a-f0-9]{64}$'),
	chunk_text_sha256 character(64) NOT NULL CHECK (chunk_text_sha256 ~ '^[a-f0-9]{64}$'),
	source_display jsonb NOT NULL CHECK (jsonb_typeof(source_display) = 'object'),
	locator_snapshot jsonb NOT NULL CHECK (jsonb_typeof(locator_snapshot) = 'object'),
	claim text NOT NULL CHECK (length(btrim(claim)) > 0),
	reason_used text NOT NULL CHECK (length(btrim(reason_used)) > 0),
	short_quote text CHECK (length(short_quote) <= 1000),
	retrieved_at timestamptz NOT NULL,
	primary_source_verification_status text NOT NULL DEFAULT 'not-required'
		CHECK (primary_source_verification_status IN ('not-required', 'pending', 'verified', 'conflict-found')),
	primary_source_verification_reference text,
	artifact_reference text,
	recorded_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_knowledge_citations_source_chunk
	ON knowledge_citations (source_id, chunk_id);

CREATE TABLE IF NOT EXISTS knowledge_repository_references (
	reference_id text PRIMARY KEY CHECK (reference_id ~ '^[a-z][a-z0-9-]*$'),
	source_id text NOT NULL REFERENCES knowledge_sources(source_id) ON DELETE CASCADE,
	chunk_id text NOT NULL REFERENCES knowledge_chunks(chunk_id) ON DELETE CASCADE,
	locator_snapshot jsonb NOT NULL CHECK (jsonb_typeof(locator_snapshot) = 'object'),
	repository_url text NOT NULL CHECK (repository_url ~ '^https://'),
	provider text NOT NULL CHECK (provider IN ('github', 'gitlab', 'bitbucket')),
	repository_path text NOT NULL,
	referenced_path text CHECK (referenced_path ~ '^/'),
	discovered_at timestamptz NOT NULL,
	approval_status text NOT NULL DEFAULT 'pending' CHECK (approval_status IN ('pending', 'approved', 'rejected')),
	retrieval_policy text NOT NULL DEFAULT 'none' CHECK (retrieval_policy IN ('none', 'metadata-only', 'clone-at-pinned-revision')),
	approval_reference text,
	canonical_url text,
	pinned_revision text,
	license_status text CHECK (license_status IN ('recognized', 'missing', 'ambiguous')),
	license_spdx text,
	checked_at timestamptz,
	UNIQUE (chunk_id, repository_url),
	CHECK (approval_status <> 'approved' OR approval_reference IS NOT NULL),
	CHECK (retrieval_policy <> 'clone-at-pinned-revision' OR pinned_revision IS NOT NULL)
);

CREATE INDEX IF NOT EXISTS ix_knowledge_repository_references_status
	ON knowledge_repository_references (approval_status, provider);

\ir /db-migrations/001-hybrid-knowledge-retrieval.sql
