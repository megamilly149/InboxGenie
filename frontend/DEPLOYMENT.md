# Frontend Deployment Guide

Quick guide for deploying InboxGenie frontend to Vercel.

## Prerequisites

- Vercel account ([vercel.com](https://vercel.com))
- Clerk account for authentication
- Deployed backend URL (e.g., `https://your-backend.onrender.com`)

## Deployment Steps

### Via Vercel Dashboard

1. **Create Project**: Dashboard → Add Project → Import GitHub repo
2. **Configure**:
   - Root Directory: `frontend`
   - Build Command: `bun run build`
   - Install Command: `bun install`
3. **Set Environment Variables** (see below)
4. **Deploy**

### Via Vercel CLI

```bash
cd frontend
vercel login
vercel link          # First time only
vercel --prod        # Deploy to production
```

## Required Environment Variables

Set in Vercel Dashboard → Project Settings → Environment Variables:

| Variable | Description | Example |
|----------|-------------|---------|
| `NEXT_PUBLIC_API_BASE_URL` | Backend API URL | `https://backend.onrender.com` |
| `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY` | Clerk publishable key | `pk_test_...` |
| `CLERK_SECRET_KEY` | Clerk secret key | `sk_test_...` |
| `NEXT_PUBLIC_CLERK_SIGN_IN_URL` | Sign-in path | `/sign-in` |
| `NEXT_PUBLIC_CLERK_SIGN_UP_URL` | Sign-up path | `/sign-up` |
| `NEXT_PUBLIC_CLERK_AFTER_SIGN_IN_URL` | Post sign-in redirect | `/` |
| `NEXT_PUBLIC_CLERK_AFTER_SIGN_UP_URL` | Post sign-up redirect | `/` |

**Important**: 
- `NEXT_PUBLIC_API_BASE_URL` must have **no trailing slash**
- Redeploy after adding/updating environment variables
