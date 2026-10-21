# Database Evidence
Collected: 2026-10-20T17:42:10+05:30
Database: amm_rag @ 127.0.0.1:5433

## Alembic current migration
```
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
e3f1a2b4c5d6 (head)
```

## Alembic history
```
079a619602c5 -> e3f1a2b4c5d6 (head), add processing_progress and processing_stage to documents
5b787f089a7a -> 079a619602c5, add chat pipeline and citation columns
4e76bb7cb45e -> 5b787f089a7a, add sequence_index to document_chunks
09ae12fa7b57 -> 4e76bb7cb45e, add embedding columns to document_chunks
68cfbf2b06ef -> 09ae12fa7b57, add processing_notes to documents
c8c2b6c3109a -> 68cfbf2b06ef, seed default roles
<base> -> c8c2b6c3109a, initial schema
```

## Table list (\dt)
```
                  List of tables
 Schema |         Name         | Type  |  Owner   
--------+----------------------+-------+----------
 public | agent_executions     | table | postgres
 public | alembic_version      | table | postgres
 public | conversations        | table | postgres
 public | document_chunks      | table | postgres
 public | document_permissions | table | postgres
 public | documents            | table | postgres
 public | feedback             | table | postgres
 public | messages             | table | postgres
 public | permissions          | table | postgres
 public | query_logs           | table | postgres
 public | retrieval_logs       | table | postgres
 public | role_permissions     | table | postgres
 public | roles                | table | postgres
 public | users                | table | postgres
 public | verification_results | table | postgres
(15 rows)

```

## Seeded roles
```
                  id                  |   name   |                             description                              
--------------------------------------+----------+----------------------------------------------------------------------
 2d24582e-f5db-4c86-bc6f-e1792881d3dc | ADMIN    | Full platform access, including admin dashboard and user management.
 03ab5173-8165-461f-be69-661b05c18a82 | EMPLOYEE | Default role for self-registered users.
 e9ef0785-7eb4-4874-983d-f258c9f5484d | FINANCE  | Access to financial reports and spreadsheets.
 aef87459-2f1c-431b-a9d9-4da862b0ef88 | HR       | Access to HR policy and employee-related documents.
 3b359576-b577-4838-b186-fb4898575c83 | MANAGER  | Departmental oversight and elevated document access.
 3ec109c8-65c1-4ba2-9189-b9ff804af02c | VIEWER   | Read-only access to non-restricted documents.
(6 rows)

```

## documents table schema (\d+ documents)
```
                                                       Table "public.documents"
       Column        |           Type           | Collation | Nullable | Default | Storage  | Compression | Stats target | Description 
---------------------+--------------------------+-----------+----------+---------+----------+-------------+--------------+-------------
 id                  | uuid                     |           | not null |         | plain    |             |              | 
 file_name           | character varying(255)   |           | not null |         | extended |             |              | 
 file_type           | character varying(20)    |           | not null |         | extended |             |              | 
 modality            | character varying(30)    |           |          |         | extended |             |              | 
 status              | character varying(20)    |           | not null |         | extended |             |              | 
 error_message       | text                     |           |          |         | extended |             |              | 
 owner_id            | uuid                     |           | not null |         | plain    |             |              | 
 storage_path        | character varying(500)   |           | not null |         | extended |             |              | 
 created_at          | timestamp with time zone |           | not null | now()   | plain    |             |              | 
 updated_at          | timestamp with time zone |           | not null | now()   | plain    |             |              | 
 processing_notes    | text                     |           |          |         | extended |             |              | 
 processing_progress | integer                  |           | not null | 0       | plain    |             |              | 
 processing_stage    | character varying(60)    |           |          |         | extended |             |              | 
Indexes:
    "documents_pkey" PRIMARY KEY, btree (id)
Foreign-key constraints:
    "documents_owner_id_fkey" FOREIGN KEY (owner_id) REFERENCES users(id)
Referenced by:
    TABLE "document_chunks" CONSTRAINT "document_chunks_document_id_fkey" FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
    TABLE "document_permissions" CONSTRAINT "document_permissions_document_id_fkey" FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
Access method: heap

```

## document_chunks table schema (\d+ document_chunks)
```
                                                  Table "public.document_chunks"
     Column      |           Type           | Collation | Nullable | Default | Storage  | Compression | Stats target | Description 
-----------------+--------------------------+-----------+----------+---------+----------+-------------+--------------+-------------
 id              | uuid                     |           | not null |         | plain    |             |              | 
 document_id     | uuid                     |           | not null |         | plain    |             |              | 
 content         | text                     |           | not null |         | extended |             |              | 
 modality        | character varying(30)    |           | not null |         | extended |             |              | 
 page_number     | integer                  |           |          |         | plain    |             |              | 
 section         | character varying(255)   |           |          |         | extended |             |              | 
 slide_number    | integer                  |           |          |         | plain    |             |              | 
 sheet_name      | character varying(255)   |           |          |         | extended |             |              | 
 cell_range      | character varying(50)    |           |          |         | extended |             |              | 
 qdrant_point_id | character varying(64)    |           |          |         | extended |             |              | 
 allowed_roles   | character varying[]      |           |          |         | extended |             |              | 
 created_at      | timestamp with time zone |           | not null | now()   | plain    |             |              | 
 embedding       | double precision[]       |           |          |         | extended |             |              | 
 embedding_model | character varying(100)   |           |          |         | extended |             |              | 
 sequence_index  | integer                  |           | not null |         | plain    |             |              | 
Indexes:
    "document_chunks_pkey" PRIMARY KEY, btree (id)
    "ix_document_chunks_qdrant_point_id" btree (qdrant_point_id)
Foreign-key constraints:
    "document_chunks_document_id_fkey" FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
Access method: heap

```

## query_logs table schema (\d+ query_logs)
```
                                                       Table "public.query_logs"
       Column        |           Type           | Collation | Nullable | Default | Storage  | Compression | Stats target | Description 
---------------------+--------------------------+-----------+----------+---------+----------+-------------+--------------+-------------
 id                  | uuid                     |           | not null |         | plain    |             |              | 
 user_id             | uuid                     |           | not null |         | plain    |             |              | 
 query_text          | text                     |           | not null |         | extended |             |              | 
 intent              | character varying(100)   |           |          |         | extended |             |              | 
 required_modalities | character varying[]      |           |          |         | extended |             |              | 
 final_answer        | text                     |           |          |         | extended |             |              | 
 confidence_score    | double precision         |           |          |         | plain    |             |              | 
 status              | character varying(30)    |           | not null |         | extended |             |              | 
 latency_ms          | integer                  |           |          |         | plain    |             |              | 
 created_at          | timestamp with time zone |           | not null | now()   | plain    |             |              | 
 pipeline            | character varying(50)    |           |          |         | extended |             |              | 
Indexes:
    "query_logs_pkey" PRIMARY KEY, btree (id)
Foreign-key constraints:
    "query_logs_user_id_fkey" FOREIGN KEY (user_id) REFERENCES users(id)
Referenced by:
    TABLE "agent_executions" CONSTRAINT "agent_executions_query_log_id_fkey" FOREIGN KEY (query_log_id) REFERENCES query_logs(id) ON DELETE CASCADE
    TABLE "retrieval_logs" CONSTRAINT "retrieval_logs_query_log_id_fkey" FOREIGN KEY (query_log_id) REFERENCES query_logs(id) ON DELETE CASCADE
    TABLE "verification_results" CONSTRAINT "verification_results_query_log_id_fkey" FOREIGN KEY (query_log_id) REFERENCES query_logs(id) ON DELETE CASCADE
Access method: heap

```

## Live row counts (all tables)
```
       tbl        | rows 
------------------+------
 document_chunks  | 1727
 documents        |    4
 feedback         |    0
 permissions      |    0
 query_logs       |   14
 retrieval_logs   |    0
 role_permissions |    0
 users            |    6
(8 rows)

```
