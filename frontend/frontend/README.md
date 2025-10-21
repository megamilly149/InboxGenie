# InboxGenie Frontend

Modern, responsive web interface for InboxGenie - AI-powered email assistance with chat, summarization, categorization, drafting, and document upload capabilities.

## Installation & Setup

```bash
# Clone and navigate to frontend
cd frontend

# Install dependencies (using Bun - faster package manager)
bun install

# Copy environment template and configure
cp .env.example .env.local
# Edit .env.local with your backend API URL
```

### Environment Configuration

Configure your environment variables in `.env.local`:

```bash
# For local development
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000

# For production (replace with your deployed backend URL)
# NEXT_PUBLIC_API_BASE_URL=https://your-backend.vercel.app
```

### Run the Development Server

```bash
# Start development server with Turbopack (faster builds)
bun dev
# or
npm run dev
```

The application will be available at `http://localhost:3000`.

## Features & Pages

### Core AI Features
- **`/chat`**: Interactive conversational AI with message history
- **`/summarize`**: Intelligent text summarization tool
- **`/categorize`**: Email categorization with confidence scores
- **`/draft`**: AI-powered email drafting with tone control

### RAG Features
- **`/suggest`**: Query your uploaded document knowledge base
- **`/upload`**: Upload documents (PDF, DOCX, TXT, MD) for RAG ingestion

## Technology Stack

- **Framework**: Next.js 15 with App Router
- **Language**: TypeScript
- **Styling**: Tailwind CSS 
- **UI Components**: Radix UI primitives
- **Package Manager**: Bun
- **Code Quality**: Biome (linting & formatting)

## Development

### Scripts

```bash
# Development
bun dev                 # Start dev server with Turbopack
bun build              # Build for production
bun start              # Start production server

# Code Quality
bun lint               # Run Biome linter
bun format             # Format code with Biome
```

## Deployment

### Vercel 

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel

# Set environment variables in Vercel dashboard
# NEXT_PUBLIC_API_BASE_URL=https://your-backend.vercel.app
```

