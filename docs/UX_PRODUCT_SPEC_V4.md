# EstateAI V4 — Product UX Specification

## Product direction
EstateAI is an Alexandria-first resale real-estate operating system. The UI should feel like a mature B2B SaaS product: dense enough for daily sales operations, calm enough for long sessions, and action-oriented rather than dashboard-as-decoration.

This specification is inspired by common real-estate CRM patterns such as operational home dashboards, lead routing, listing/inventory management, pipeline visibility, activity timelines, marketing and reporting. It intentionally does not copy any vendor's visual design, proprietary assets, or exact screen layout.

## Global navigation

- Dashboard
- Leads
- Properties
- Projects
- Sales Pipeline
- Tasks & Follow-ups
- Conversations
- AI Copilot
- Analytics
- Marketing Studio
- Knowledge Base
- Import & Upload
- Integrations
- Settings

Navigation is grouped into Overview, Sales, Intelligence, and Administration.

## Global shell

- Persistent desktop sidebar with expanded/collapsed states.
- Mobile drawer.
- Sidebar direction follows locale: right in Arabic, left in English.
- Sticky top bar with global search, AI Assistant shortcut, notifications and user/workspace menu.
- Light / Dark / System theme.
- Arabic RTL / English LTR with layout mirroring, not only translated strings.

## Dashboard

The dashboard is an operational command center.

### Header
- Greeting
- Workspace/context
- Add Lead quick action
- Demo/workspace status

### KPI strip
- Total leads
- Hot leads
- Active listings
- Pipeline value / deals
- Secondary metrics: conversion, viewings, overdue follow-ups

### AI briefing
The briefing summarizes current database facts and recommends attention areas. It must never invent metrics.

### Quick actions
- Add lead
- Add property
- Import data
- Create marketing campaign

### Sales operations
- Pipeline funnel
- Priority queue
- Overdue follow-ups
- Hot leads
- Viewings
- Conversion

### Team activity
- Agent leaderboard
- Recent activity timeline

## Leads

Default view: table + optional Kanban toggle.

Columns should prioritize operational information:
- Lead
- Source
- Status
- Temperature
- Score
- Budget
- Area
- Assigned agent
- Last contact
- Next action
- SLA status

Lead detail should become a Client 360 workspace with profile, requirement summary, timeline, matched properties, tasks, conversations and AI next-best-action.

## Properties

Default view: inventory table/grid.

Each property should expose:
- Availability
- Price
- Location
- Area
- Bedrooms/bathrooms
- Owner/source
- Assigned agent
- Property quality/completeness score
- Media count

Property 360 tabs:
Overview / Media / Documents / Matching Leads / Activity / Marketing.

## Import & Upload

One import center for CSV, XLSX, JSON and approved document/media uploads.

Workflow:
Upload → inspect → map → preview → validate → duplicate detection → import → report.

AI extraction creates drafts; it never silently publishes extracted property data.

## Marketing Studio

Three-column mental model:
1. Brief / property / campaign inputs
2. AI-generated content and variants
3. Approval, schedule and performance context

Content types:
- Reel scripts
- Captions
- Ad concepts
- Headlines
- Stories
- WhatsApp drafts
- Portal descriptions
- Email

AI budget outputs are estimates, never represented as actual platform spend.

## AI Copilot

The assistant is tool-grounded. It should query CRM data and RAG sources instead of hallucinating facts.

Core actions:
- Search leads
- Search properties
- Match properties to a lead
- Find overdue follow-ups
- Summarize a client
- Explain a deal
- Search knowledge base
- Summarize marketing performance
- Recommend next best action

## Knowledge Base / RAG

Organization-isolated knowledge library with categories, document status, indexing state, version, permissions and source citations.

AI answers must show supporting sources and explicitly say when the knowledge base is insufficient.

## Integrations

Use first-class connector cards for Property Finder, Bayut, Dubizzle, Aqarmap, Meta/Facebook Lead Ads, Instagram, TikTok, WhatsApp and Website.

A connector may be Connected, Needs setup, Unsupported, or Import-only. Never imply an integration exists when only a manual/CSV route is available.

No scraping, CAPTCHA bypass, authentication bypass, or rate-limit circumvention.

## Design system

- Rounded 12–16px cards.
- Thin borders and restrained shadows.
- Strong typography hierarchy.
- Sky/blue as the primary product accent.
- Status colors reserved for semantic meaning.
- High information density without tiny text.
- Consistent empty/loading/error states.
- Keyboard and mobile accessibility.

## Product differentiation

EstateAI should win on the combination of:

CRM + Inventory + AI matching + RAG + Marketing AI + source attribution + operational automation.

The UI should make that integration visible without turning the product into a collection of disconnected AI demos.
