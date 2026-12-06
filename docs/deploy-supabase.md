# Deploy Nexus with Supabase

Nexus can use Supabase for its Postgres database and private document storage. The application still runs locally with SQLite and local files, so this configuration is only needed for an online deployment.

## 1. Create Supabase resources

1. Create a Supabase project.
2. In **Storage**, create a **private** bucket named `documents`.
3. In **Project Settings → Database**, copy the pooled Postgres connection string.
4. In **Project Settings → API**, copy the project URL and the `service_role` key. Keep this key only on the backend; never expose it in the frontend.

## 2. Configure the backend host

Set these environment variables on Render, Railway, Fly.io, or your chosen backend host:

```env
APP_ENV=production
DEBUG=false
DATABASE_URL=postgresql://...
STORAGE_BACKEND=supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
SUPABASE_STORAGE_BUCKET=documents
SECRET_KEY=a-unique-32-character-or-longer-secret
SYSTEM_API_KEY=a-different-unique-32-character-or-longer-secret
CORS_ORIGINS=https://your-frontend-domain
TRUSTED_HOSTS=your-backend-domain
RATE_LIMIT_ENABLED=true
TASK_QUEUE_ENABLED=false
```

Start with `TASK_QUEUE_ENABLED=false` for a small deployment. Document processing uses the API background task. Enable Redis/RQ later when uploads become frequent or files are large.

## 3. Configure the frontend host

Deploy `frontend` to Vercel or another Next.js host and set:

```env
NEXT_PUBLIC_API_URL=https://your-backend-domain
```

Then replace `CORS_ORIGINS` and `TRUSTED_HOSTS` on the backend with the deployed frontend and backend domains.

## 4. Verify before sharing

1. Visit `https://your-backend-domain/ready`.
2. Visit `https://your-backend-domain/metrics`.
3. Register a new account.
4. Upload a small PDF and wait for its status to become `Ready`.
5. Download it and ask a chat question that should cite it.
