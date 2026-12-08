# DDL build plan (generated — do not edit)

Run steps in order. `<id:x>` = data source ID recorded in registry/notion_ids.json.
Within a step, send one `update_data_source` call per database. Steps are
dependency levels: never merge two steps into one call (Notion rejects a
formula that reads a property created in the same call).

## Step 1 — create databases (plain properties only)

### Organizations (`organizations`, parent: system)
```sql
CREATE TABLE (
  "Record ID" UNIQUE_ID PREFIX 'DA-ORG',
  "Owner" PEOPLE COMMENT 'Accountable person. On Tasks this is the assignee.',
  "Confidentiality" SELECT('Public', 'Internal', 'Confidential', 'Restricted') COMMENT 'Label, not enforcement. Enforcement = page placement + sharing.',
  "Created" CREATED_TIME,
  "Last Edited" LAST_EDITED_TIME,
  "Source" SELECT('Manual', 'Client-Provided', 'Meeting', 'Imported', 'Agent-Generated', 'Web Research'),
  "Source Link" URL COMMENT 'Pointer to system of record (Drive, repo, e-sign). Never credentials.',
  "Name" TITLE,
  "Relationship" MULTI_SELECT('Client', 'Prospect', 'Partner', 'Vendor', 'Referral Source'),
  "Status" SELECT('Active', 'Dormant', 'Former', 'Do Not Contact'),
  "Tier" SELECT('Strategic', 'Core', 'Transactional'),
  "Industry" SELECT('Private Lending', 'Banking', 'Financial Services', 'Legal Services', 'Real Estate', 'Professional Services', 'Media & Digital Publishing', 'Other'),
  "Company Size" SELECT('1-10', '11-50', '51-200', '201-1000', '1000+'),
  "Website" URL,
  "Location" RICH_TEXT,
  "Summary" RICH_TEXT COMMENT '2-3 sentence profile for humans and agents.',
  "Data Handling Notes" RICH_TEXT COMMENT 'NDA / data-use constraints. Describe, never store, client data.'
)
```

### People (`people`, parent: system)
```sql
CREATE TABLE (
  "Record ID" UNIQUE_ID PREFIX 'DA-PPL',
  "Owner" PEOPLE COMMENT 'Accountable person. On Tasks this is the assignee.',
  "Confidentiality" SELECT('Public', 'Internal', 'Confidential', 'Restricted') COMMENT 'Label, not enforcement. Enforcement = page placement + sharing.',
  "Created" CREATED_TIME,
  "Last Edited" LAST_EDITED_TIME,
  "Source" SELECT('Manual', 'Client-Provided', 'Meeting', 'Imported', 'Agent-Generated', 'Web Research'),
  "Source Link" URL COMMENT 'Pointer to system of record (Drive, repo, e-sign). Never credentials.',
  "Name" TITLE,
  "Person Type" SELECT('Founder', 'Employee', 'Contractor', 'Client Contact', 'Prospect Contact', 'Partner Contact', 'Vendor Contact'),
  "Status" SELECT('Active', 'Inactive'),
  "Job Title" RICH_TEXT,
  "Email" EMAIL,
  "Phone" PHONE_NUMBER,
  "LinkedIn" URL,
  "Notion User" PEOPLE COMMENT 'Set for internal people with a Notion account.',
  "Relationship Strength" SELECT('Cold', 'Warm', 'Strong', 'Champion'),
  "Capabilities" MULTI_SELECT('Data Engineering & Architecture', 'Analytics & Decision Science', 'AI & Intelligent Automation', 'Custom Application Development', 'Data & Technology Strategy') COMMENT 'Internal people: which service lines they can deliver.'
)
```

### Opportunities (`opportunities`, parent: system)
```sql
CREATE TABLE (
  "Record ID" UNIQUE_ID PREFIX 'DA-OPP',
  "Owner" PEOPLE COMMENT 'Accountable person. On Tasks this is the assignee.',
  "Confidentiality" SELECT('Public', 'Internal', 'Confidential', 'Restricted') COMMENT 'Label, not enforcement. Enforcement = page placement + sharing.',
  "Created" CREATED_TIME,
  "Last Edited" LAST_EDITED_TIME,
  "Source" SELECT('Manual', 'Client-Provided', 'Meeting', 'Imported', 'Agent-Generated', 'Web Research'),
  "Source Link" URL COMMENT 'Pointer to system of record (Drive, repo, e-sign). Never credentials.',
  "Service Lines" MULTI_SELECT('Data Engineering & Architecture', 'Analytics & Decision Science', 'AI & Intelligent Automation', 'Custom Application Development', 'Data & Technology Strategy'),
  "Name" TITLE,
  "Stage" STATUS('Lead':default:to_do, 'Qualified':default:to_do, 'Discovery':default:in_progress, 'Proposal':default:in_progress, 'Negotiation':default:in_progress, 'Won':default:complete, 'Lost':default:complete, 'Disqualified':default:complete),
  "Engagement Model" SELECT('Fractional Leadership', 'Ongoing Consulting & Engineering', 'Defined Project Engagement', 'Fixed-Fee Solution Development', 'Advisory & Discovery', 'Training & Workshops'),
  "Pricing Model" SELECT('Fixed Fee', 'Time & Materials', 'Retainer', 'Value-Based', 'Non-Billable'),
  "Estimated Value" NUMBER FORMAT 'dollar',
  "Probability" NUMBER FORMAT 'percent',
  "Expected Close Date" DATE,
  "Lead Source" SELECT('Referral', 'Network', 'Inbound', 'Content', 'Outbound', 'Partner', 'Repeat Client'),
  "Next Step" RICH_TEXT,
  "Next Step Date" DATE,
  "Loss Reason" SELECT('Price', 'Timing', 'Scope', 'Competitor', 'No Decision', 'Not a Fit'),
  "Proposal Link" URL
)
```

### Projects (`projects`, parent: system)
```sql
CREATE TABLE (
  "Record ID" UNIQUE_ID PREFIX 'DA-PRJ',
  "Owner" PEOPLE COMMENT 'Accountable person. On Tasks this is the assignee.',
  "Confidentiality" SELECT('Public', 'Internal', 'Confidential', 'Restricted') COMMENT 'Label, not enforcement. Enforcement = page placement + sharing.',
  "Created" CREATED_TIME,
  "Last Edited" LAST_EDITED_TIME,
  "Operating Area" SELECT('Executive', 'Clients', 'Delivery', 'Knowledge', 'Business Development', 'Finance', 'Marketing', 'Operations & People', 'Strategy'),
  "Service Lines" MULTI_SELECT('Data Engineering & Architecture', 'Analytics & Decision Science', 'AI & Intelligent Automation', 'Custom Application Development', 'Data & Technology Strategy'),
  "Name" TITLE,
  "Project Type" SELECT('Client Engagement', 'Internal Initiative', 'Business Development', 'Marketing', 'Operations'),
  "Status" STATUS('Not Started':default:to_do, 'Planning':default:to_do, 'Active':default:in_progress, 'On Hold':default:in_progress, 'Completed':default:complete, 'Cancelled':default:complete),
  "Health" SELECT('On Track', 'At Risk', 'Off Track'),
  "Engagement Model" SELECT('Fractional Leadership', 'Ongoing Consulting & Engineering', 'Defined Project Engagement', 'Fixed-Fee Solution Development', 'Advisory & Discovery', 'Training & Workshops'),
  "Pricing Model" SELECT('Fixed Fee', 'Time & Materials', 'Retainer', 'Value-Based', 'Non-Billable'),
  "Start Date" DATE,
  "Target End Date" DATE,
  "Actual End Date" DATE,
  "Budget" NUMBER FORMAT 'dollar',
  "Summary" RICH_TEXT,
  "Workspace Link" URL COMMENT 'Client repo / Drive folder pointer. No client data in Notion unless authorized.',
  "Reuse Notes" RICH_TEXT COMMENT 'What from this project could be standardized or reused. Feeds Service Offerings → Standardization Opportunities.'
)
```

### Tasks (`tasks`, parent: system)
```sql
CREATE TABLE (
  "Record ID" UNIQUE_ID PREFIX 'DA-TSK',
  "Owner" PEOPLE COMMENT 'Accountable person. On Tasks this is the assignee.',
  "Confidentiality" SELECT('Public', 'Internal', 'Confidential', 'Restricted') COMMENT 'Label, not enforcement. Enforcement = page placement + sharing.',
  "Created" CREATED_TIME,
  "Last Edited" LAST_EDITED_TIME,
  "Operating Area" SELECT('Executive', 'Clients', 'Delivery', 'Knowledge', 'Business Development', 'Finance', 'Marketing', 'Operations & People', 'Strategy'),
  "Name" TITLE,
  "Status" STATUS('Backlog':default:to_do, 'To Do':default:to_do, 'In Progress':default:in_progress, 'Blocked':default:in_progress, 'In Review':default:in_progress, 'Done':default:complete, 'Cancelled':default:complete),
  "Priority" SELECT('P1 Urgent', 'P2 High', 'P3 Normal', 'P4 Low'),
  "Due Date" DATE,
  "Task Type" SELECT('Delivery', 'Admin', 'Sales', 'Marketing', 'Finance', 'Learning', 'Risk / Issue'),
  "Estimate Hours" NUMBER
)
```

### Meetings & Interactions (`meetings`, parent: system)
```sql
CREATE TABLE (
  "Record ID" UNIQUE_ID PREFIX 'DA-MTG',
  "Owner" PEOPLE COMMENT 'Accountable person. On Tasks this is the assignee.',
  "Confidentiality" SELECT('Public', 'Internal', 'Confidential', 'Restricted') COMMENT 'Label, not enforcement. Enforcement = page placement + sharing.',
  "Created" CREATED_TIME,
  "Last Edited" LAST_EDITED_TIME,
  "Source" SELECT('Manual', 'Client-Provided', 'Meeting', 'Imported', 'Agent-Generated', 'Web Research'),
  "Source Link" URL COMMENT 'Pointer to system of record (Drive, repo, e-sign). Never credentials.',
  "Operating Area" SELECT('Executive', 'Clients', 'Delivery', 'Knowledge', 'Business Development', 'Finance', 'Marketing', 'Operations & People', 'Strategy'),
  "Name" TITLE,
  "Date" DATE,
  "Interaction Type" SELECT('Client Meeting', 'Sales Call', 'Workshop', 'Internal', 'Email Thread', 'Networking', 'Weekly Review', 'Monthly Review', 'Quarterly Review'),
  "Summary" RICH_TEXT COMMENT '3-5 sentence outcome summary; primary field agents read.',
  "Recording Link" URL
)
```

### Knowledge Base (`knowledge`, parent: system)
```sql
CREATE TABLE (
  "Record ID" UNIQUE_ID PREFIX 'DA-KB',
  "Owner" PEOPLE COMMENT 'Accountable person. On Tasks this is the assignee.',
  "Confidentiality" SELECT('Public', 'Internal', 'Confidential', 'Restricted') COMMENT 'Label, not enforcement. Enforcement = page placement + sharing.',
  "Created" CREATED_TIME,
  "Last Edited" LAST_EDITED_TIME,
  "Source" SELECT('Manual', 'Client-Provided', 'Meeting', 'Imported', 'Agent-Generated', 'Web Research'),
  "Source Link" URL COMMENT 'Pointer to system of record (Drive, repo, e-sign). Never credentials.',
  "Last Reviewed" DATE,
  "Review Cycle" SELECT('Monthly', 'Quarterly', 'Semi-Annual', 'Annual', 'None'),
  "Operating Area" SELECT('Executive', 'Clients', 'Delivery', 'Knowledge', 'Business Development', 'Finance', 'Marketing', 'Operations & People', 'Strategy'),
  "Service Lines" MULTI_SELECT('Data Engineering & Architecture', 'Analytics & Decision Science', 'AI & Intelligent Automation', 'Custom Application Development', 'Data & Technology Strategy'),
  "Title" TITLE,
  "Knowledge Type" SELECT('Company Profile', 'Methodology', 'Playbook', 'Reusable Asset', 'SOP', 'Technical Guide', 'Architecture', 'Decision Record', 'Policy', 'Template Guide', 'Reference', 'Research', 'Lesson Learned'),
  "Status" STATUS('Draft':default:to_do, 'In Review':default:in_progress, 'Published':default:complete, 'Deprecated':default:complete),
  "Industries" MULTI_SELECT('Private Lending', 'Banking', 'Financial Services', 'Legal Services', 'Real Estate', 'Professional Services', 'Media & Digital Publishing', 'Other') COMMENT 'Industry-specific knowledge (e.g. lending data models, legal doc AI).',
  "Topics" MULTI_SELECT('Data Platforms', 'Data Modeling', 'Data Governance', 'BI & Reporting', 'Forecasting', 'GenAI', 'Agents & Automation', 'Document Intelligence', 'Cloud', 'Security', 'Pricing', 'Sales', 'Delivery Method', 'Hiring', 'Brand'),
  "Asset Format" SELECT('Code Repository', 'Accelerator', 'Template', 'Framework', 'Checklist', 'Prompt Library', 'Data Model', 'Workshop Kit') COMMENT 'For Reusable Asset / Methodology: what form it takes.',
  "Repository Link" URL COMMENT 'Where a reusable asset lives (GitHub, Drive). Never credentials.',
  "Audience" SELECT('Internal', 'Client-Shareable', 'Public'),
  "Summary" RICH_TEXT COMMENT '1-3 sentence abstract. Required before Published.',
  "Is Canonical" CHECKBOX COMMENT 'Authoritative page for its topic.',
  "Version" RICH_TEXT
)
```

### Service Offerings (`services`, parent: system)
```sql
CREATE TABLE (
  "Record ID" UNIQUE_ID PREFIX 'DA-SVC',
  "Owner" PEOPLE COMMENT 'Accountable person. On Tasks this is the assignee.',
  "Confidentiality" SELECT('Public', 'Internal', 'Confidential', 'Restricted') COMMENT 'Label, not enforcement. Enforcement = page placement + sharing.',
  "Created" CREATED_TIME,
  "Last Edited" LAST_EDITED_TIME,
  "Last Reviewed" DATE,
  "Review Cycle" SELECT('Monthly', 'Quarterly', 'Semi-Annual', 'Annual', 'None'),
  "Name" TITLE,
  "Service Line" SELECT('Data Engineering & Architecture', 'Analytics & Decision Science', 'AI & Intelligent Automation', 'Custom Application Development', 'Data & Technology Strategy'),
  "Commercial Availability" SELECT('In Development', 'Emerging', 'Available', 'Featured', 'Paused', 'Retired') COMMENT 'Can we sell it today? Independent of Technical Capability and Current Maturity.',
  "Technical Capability" SELECT('Exploring', 'Developing', 'Proficient', 'Expert') COMMENT 'Depth of delivery expertise. Independent of packaging (maturity) and sales status.',
  "Strategic Priority" SELECT('Flagship', 'Core', 'Opportunistic', 'Sunset'),
  "Current Maturity" SELECT('Emerging', 'Custom', 'Repeatable', 'Standardized', 'Productized') COMMENT 'Founder assessment. Standardized/Productized only with evidence (see Maturity Check).',
  "Target Maturity" SELECT('Emerging', 'Custom', 'Repeatable', 'Standardized', 'Productized'),
  "Summary" RICH_TEXT COMMENT 'What the offering is, 1-2 sentences (agent abstract).',
  "Business Problems Solved" RICH_TEXT,
  "Target Buyer" MULTI_SELECT('CEO / Founder', 'CFO / Finance Leader', 'COO / Operations Leader', 'CIO / CTO', 'Chief Data / Analytics Officer', 'Head of Lending / Credit', 'Managing Partner / Legal Ops', 'Marketing Leader', 'Product Leader'),
  "Industry Specializations" MULTI_SELECT('Private Lending', 'Banking', 'Financial Services', 'Legal Services', 'Real Estate', 'Professional Services', 'Media & Digital Publishing', 'Other') COMMENT 'Where we specialize. NOT an eligibility restriction: every offering is available to every industry.',
  "Engagement Models" MULTI_SELECT('Fractional Leadership', 'Ongoing Consulting & Engineering', 'Defined Project Engagement', 'Fixed-Fee Solution Development', 'Advisory & Discovery', 'Training & Workshops'),
  "Pricing Models" MULTI_SELECT('Fixed Fee', 'Time & Materials', 'Retainer', 'Value-Based', 'Non-Billable'),
  "Billing Cadences" MULTI_SELECT('Weekly', 'Bi-Weekly', 'Monthly', 'Quarterly', 'Milestone-Based', 'Upfront', 'On Completion') COMMENT 'Supported invoicing cadences, independent of pricing model.',
  "Starting Price" NUMBER FORMAT 'dollar' COMMENT 'Left blank until pricing is set.',
  "Indicative Duration" MULTI_SELECT('1-2 Weeks', '3-6 Weeks', '2-3 Months', '3-6 Months', '6-12 Months', '12+ Months', 'Ongoing') COMMENT 'Contiguous span of ranges from smaller to enterprise-complexity engagements. Indicative, not contractual.',
  "Duration Drivers" RICH_TEXT COMMENT 'What pushes an engagement toward the long end (scale, systems, regulation, stakeholders).',
  "Indicative Deliverables" RICH_TEXT COMMENT 'Indicative, not contractual. Contracted scope lives in the SOW (Agreements).',
  "Standardization Opportunities" RICH_TEXT COMMENT 'What to template, automate or package next. Fed by Projects → Reuse Notes.'
)
```

### Outcomes (`outcomes`, parent: system)
```sql
CREATE TABLE (
  "Record ID" UNIQUE_ID PREFIX 'DA-OUT',
  "Owner" PEOPLE COMMENT 'Accountable person. On Tasks this is the assignee.',
  "Confidentiality" SELECT('Public', 'Internal', 'Confidential', 'Restricted') COMMENT 'Label, not enforcement. Enforcement = page placement + sharing.',
  "Created" CREATED_TIME,
  "Last Edited" LAST_EDITED_TIME,
  "Source" SELECT('Manual', 'Client-Provided', 'Meeting', 'Imported', 'Agent-Generated', 'Web Research'),
  "Source Link" URL COMMENT 'Pointer to system of record (Drive, repo, e-sign). Never credentials.',
  "Outcome" TITLE,
  "Outcome Category" SELECT('Revenue Growth', 'Cost Reduction', 'Time Savings', 'Risk Reduction', 'Decision Quality', 'Compliance', 'Customer Experience', 'Capability Built'),
  "Metric" RICH_TEXT COMMENT 'e.g. ''Loan file review time''.',
  "Before" RICH_TEXT,
  "After" RICH_TEXT,
  "Quantified Value" NUMBER FORMAT 'dollar' COMMENT 'Annualized $ impact where measurable.',
  "Evidence Level" SELECT('Client-Verified', 'Measured', 'Estimated', 'Anecdotal'),
  "Date Achieved" DATE,
  "Approved for Public Use" CHECKBOX COMMENT 'Client consent to cite publicly.'
)
```

### Agreements (`agreements`, parent: restricted)
```sql
CREATE TABLE (
  "Record ID" UNIQUE_ID PREFIX 'DA-AGR',
  "Owner" PEOPLE COMMENT 'Accountable person. On Tasks this is the assignee.',
  "Confidentiality" SELECT('Public', 'Internal', 'Confidential', 'Restricted') COMMENT 'Label, not enforcement. Enforcement = page placement + sharing.',
  "Created" CREATED_TIME,
  "Last Edited" LAST_EDITED_TIME,
  "Name" TITLE,
  "Agreement Type" SELECT('MSA', 'SOW', 'NDA', 'Change Order', 'Subcontractor Agreement', 'Partner Agreement'),
  "Status" STATUS('Draft':default:to_do, 'Under Review':default:in_progress, 'Out for Signature':default:in_progress, 'Active':default:complete, 'Expired':default:complete, 'Terminated':default:complete),
  "Engagement Model" SELECT('Fractional Leadership', 'Ongoing Consulting & Engineering', 'Defined Project Engagement', 'Fixed-Fee Solution Development', 'Advisory & Discovery', 'Training & Workshops'),
  "Pricing Model" SELECT('Fixed Fee', 'Time & Materials', 'Retainer', 'Value-Based', 'Non-Billable'),
  "Contract Value" NUMBER FORMAT 'dollar',
  "Start Date" DATE,
  "End Date" DATE,
  "Billing Cadence" SELECT('Weekly', 'Bi-Weekly', 'Monthly', 'Quarterly', 'Milestone-Based', 'Upfront', 'On Completion'),
  "Payment Terms" SELECT('Due on Receipt', 'Net 15', 'Net 30', 'Net 45', 'Net 60'),
  "Document Link" URL
)
```

### Invoices (`invoices`, parent: restricted)
```sql
CREATE TABLE (
  "Record ID" UNIQUE_ID PREFIX 'DA-INV',
  "Owner" PEOPLE COMMENT 'Accountable person. On Tasks this is the assignee.',
  "Confidentiality" SELECT('Public', 'Internal', 'Confidential', 'Restricted') COMMENT 'Label, not enforcement. Enforcement = page placement + sharing.',
  "Created" CREATED_TIME,
  "Last Edited" LAST_EDITED_TIME,
  "Invoice Number" TITLE,
  "Status" STATUS('Draft':default:to_do, 'Sent':default:in_progress, 'Paid':default:complete, 'Void':default:complete),
  "Amount" NUMBER FORMAT 'dollar',
  "Issue Date" DATE,
  "Due Date" DATE,
  "Paid Date" DATE,
  "Payment Method" SELECT('ACH', 'Wire', 'Check', 'Card', 'Other'),
  "Invoice File Link" URL
)
```

### Content (`content`, parent: system)
```sql
CREATE TABLE (
  "Record ID" UNIQUE_ID PREFIX 'DA-CNT',
  "Owner" PEOPLE COMMENT 'Accountable person. On Tasks this is the assignee.',
  "Confidentiality" SELECT('Public', 'Internal', 'Confidential', 'Restricted') COMMENT 'Label, not enforcement. Enforcement = page placement + sharing.',
  "Created" CREATED_TIME,
  "Last Edited" LAST_EDITED_TIME,
  "Service Lines" MULTI_SELECT('Data Engineering & Architecture', 'Analytics & Decision Science', 'AI & Intelligent Automation', 'Custom Application Development', 'Data & Technology Strategy'),
  "Title" TITLE,
  "Content Type" SELECT('LinkedIn Post', 'Article', 'Newsletter', 'Case Study', 'Talk / Webinar', 'Website Page', 'Whitepaper'),
  "Status" STATUS('Idea':default:to_do, 'Planned':default:to_do, 'Drafting':default:in_progress, 'In Review':default:in_progress, 'Scheduled':default:in_progress, 'Published':default:complete, 'Archived':default:complete),
  "Target Industries" MULTI_SELECT('Private Lending', 'Banking', 'Financial Services', 'Legal Services', 'Real Estate', 'Professional Services', 'Media & Digital Publishing', 'Other'),
  "Channel" MULTI_SELECT('LinkedIn', 'Website', 'Newsletter', 'YouTube', 'Conference', 'Podcast'),
  "Publish Date" DATE,
  "Campaign" SELECT('Brand Launch', 'Thought Leadership', 'Case Studies', 'Service Launch'),
  "Published URL" URL,
  "Client Approved" CHECKBOX COMMENT 'Required before publishing anything naming a client.'
)
```

### Goals (`goals`, parent: system)
```sql
CREATE TABLE (
  "Record ID" UNIQUE_ID PREFIX 'DA-GOL',
  "Owner" PEOPLE COMMENT 'Accountable person. On Tasks this is the assignee.',
  "Confidentiality" SELECT('Public', 'Internal', 'Confidential', 'Restricted') COMMENT 'Label, not enforcement. Enforcement = page placement + sharing.',
  "Created" CREATED_TIME,
  "Last Edited" LAST_EDITED_TIME,
  "Operating Area" SELECT('Executive', 'Clients', 'Delivery', 'Knowledge', 'Business Development', 'Finance', 'Marketing', 'Operations & People', 'Strategy'),
  "Name" TITLE,
  "Level" SELECT('Annual Goal', 'Quarterly Objective', 'Key Result'),
  "Period" RICH_TEXT COMMENT 'FY2026, 2026-H1 or 2026-Q3. Any year; no schema change needed.',
  "Status" STATUS('Not Started':default:to_do, 'In Progress':default:in_progress, 'Achieved':default:complete, 'Missed':default:complete, 'Dropped':default:complete),
  "Health" SELECT('On Track', 'At Risk', 'Off Track'),
  "Metric" RICH_TEXT,
  "Baseline" NUMBER,
  "Target" NUMBER,
  "Current" NUMBER
)
```

## Step 2 — relations (two-way)

- `<id:organizations>`: `ADD COLUMN "People" RELATION('<id:people>', DUAL 'Organization')`
- `<id:organizations>`: `ADD COLUMN "Opportunities" RELATION('<id:opportunities>', DUAL 'Organization')`
- `<id:organizations>`: `ADD COLUMN "Projects" RELATION('<id:projects>', DUAL 'Organization')`
- `<id:organizations>`: `ADD COLUMN "Agreements" RELATION('<id:agreements>', DUAL 'Organization')`
- `<id:organizations>`: `ADD COLUMN "Invoices" RELATION('<id:invoices>', DUAL 'Organization')`
- `<id:organizations>`: `ADD COLUMN "Meetings" RELATION('<id:meetings>', DUAL 'Organizations')`
- `<id:organizations>`: `ADD COLUMN "Knowledge" RELATION('<id:knowledge>', DUAL 'Organizations')`
- `<id:people>`: `ADD COLUMN "Meetings" RELATION('<id:meetings>', DUAL 'Attendees')`
- `<id:opportunities>`: `ADD COLUMN "Contacts" RELATION('<id:people>', DUAL 'Opportunities')`
- `<id:opportunities>`: `ADD COLUMN "Service Offerings" RELATION('<id:services>', DUAL 'Opportunities')`
- `<id:opportunities>`: `ADD COLUMN "Meetings" RELATION('<id:meetings>', DUAL 'Opportunity')`
- `<id:projects>`: `ADD COLUMN "Opportunity" RELATION('<id:opportunities>', DUAL 'Projects')`
- `<id:projects>`: `ADD COLUMN "Service Offerings" RELATION('<id:services>', DUAL 'Projects')`
- `<id:projects>`: `ADD COLUMN "Agreement" RELATION('<id:agreements>', DUAL 'Projects')`
- `<id:projects>`: `ADD COLUMN "Team" RELATION('<id:people>', DUAL 'Projects')`
- `<id:projects>`: `ADD COLUMN "Goals" RELATION('<id:goals>', DUAL 'Projects')`
- `<id:projects>`: `ADD COLUMN "Tasks" RELATION('<id:tasks>', DUAL 'Project')`
- `<id:projects>`: `ADD COLUMN "Meetings" RELATION('<id:meetings>', DUAL 'Project')`
- `<id:projects>`: `ADD COLUMN "Knowledge" RELATION('<id:knowledge>', DUAL 'Projects')`
- `<id:projects>`: `ADD COLUMN "Invoices" RELATION('<id:invoices>', DUAL 'Project')`
- `<id:projects>`: `ADD COLUMN "Outcomes" RELATION('<id:outcomes>', DUAL 'Project')`
- `<id:tasks>`: `ADD COLUMN "Parent Task" RELATION('<id:tasks>', DUAL 'Sub-Tasks' 'sub_tasks')`
- `<id:tasks>`: `ADD COLUMN "Meeting" RELATION('<id:meetings>', DUAL 'Action Items')`
- `<id:knowledge>`: `ADD COLUMN "Service Offerings" RELATION('<id:services>', DUAL 'Knowledge')`
- `<id:knowledge>`: `ADD COLUMN "Meetings" RELATION('<id:meetings>', DUAL 'Knowledge')`
- `<id:knowledge>`: `ADD COLUMN "Supersedes" RELATION('<id:knowledge>', DUAL 'Superseded By' 'superseded_by')`
- `<id:outcomes>`: `ADD COLUMN "Service Offerings" RELATION('<id:services>', DUAL 'Outcomes')`
- `<id:agreements>`: `ADD COLUMN "Opportunity" RELATION('<id:opportunities>', DUAL 'Agreements')`
- `<id:agreements>`: `ADD COLUMN "Parent Agreement" RELATION('<id:agreements>', DUAL 'Child Agreements' 'child_agreements')`
- `<id:invoices>`: `ADD COLUMN "Agreement" RELATION('<id:agreements>', DUAL 'Invoices')`
- `<id:content>`: `ADD COLUMN "Service Offerings" RELATION('<id:services>', DUAL 'Content')`
- `<id:content>`: `ADD COLUMN "Source Knowledge" RELATION('<id:knowledge>', DUAL 'Content')`
- `<id:content>`: `ADD COLUMN "Outcomes" RELATION('<id:outcomes>', DUAL 'Content')`
- `<id:goals>`: `ADD COLUMN "Parent Goal" RELATION('<id:goals>', DUAL 'Sub-Goals' 'sub_goals')`

## Step 3 — dependency level 1 (formulas and rollups)

- `<id:organizations>`: `ADD COLUMN "Industry Focus" FORMULA('if(empty(prop("Industry")), "", if(prop("Industry") == "Private Lending" or prop("Industry") == "Banking" or prop("Industry") == "Financial Services" or prop("Industry") == "Legal Services", "Primary", "Secondary"))') COMMENT 'Primary = a specialization industry.'`
- `<id:opportunities>`: `ADD COLUMN "Weighted Value" FORMULA('prop("Estimated Value") * prop("Probability")')`
- `<id:projects>`: `ADD COLUMN "Is Active" FORMULA('if(prop("Status") == "Active", 1, 0)')`
- `<id:projects>`: `ADD COLUMN "Is Delivered" FORMULA('if(prop("Status") == "Completed" and prop("Project Type") == "Client Engagement", 1, 0)') COMMENT '1 for a completed client engagement; drives maturity evidence.'`
- `<id:tasks>`: `ADD COLUMN "Is Done" FORMULA('if(prop("Status") == "Cancelled", toNumber(""), if(prop("Status") == "Done", 1, 0))')`
- `<id:tasks>`: `ADD COLUMN "Is Overdue" FORMULA('not empty(prop("Due Date")) and prop("Due Date") < today() and prop("Status") != "Done" and prop("Status") != "Cancelled"')`
- `<id:knowledge>`: `ADD COLUMN "Next Review" FORMULA('if(empty(prop("Last Reviewed")), today(), dateAdd(prop("Last Reviewed"), ifs(prop("Review Cycle") == "Monthly", 1, prop("Review Cycle") == "Quarterly", 3, prop("Review Cycle") == "Semi-Annual", 6, 12), "months"))')`
- `<id:knowledge>`: `ADD COLUMN "Is Methodology" FORMULA('if((prop("Knowledge Type") == "Methodology" or prop("Knowledge Type") == "Playbook") and prop("Status") == "Published", 1, 0)') COMMENT '1 for a published Methodology or Playbook; maturity evidence.'`
- `<id:knowledge>`: `ADD COLUMN "Is Reusable Asset" FORMULA('if(prop("Knowledge Type") == "Reusable Asset" and prop("Status") == "Published", 1, 0)') COMMENT '1 for a published Reusable Asset; maturity evidence.'`
- `<id:services>`: `ADD COLUMN "Next Review" FORMULA('if(empty(prop("Last Reviewed")), today(), dateAdd(prop("Last Reviewed"), ifs(prop("Review Cycle") == "Monthly", 1, prop("Review Cycle") == "Quarterly", 3, prop("Review Cycle") == "Semi-Annual", 6, 12), "months"))')`
- `<id:invoices>`: `ADD COLUMN "Paid Amount" FORMULA('if(prop("Status") == "Paid", prop("Amount"), 0)')`
- `<id:invoices>`: `ADD COLUMN "Outstanding Amount" FORMULA('if(prop("Status") == "Sent", prop("Amount"), 0)')`
- `<id:invoices>`: `ADD COLUMN "Billed Amount" FORMULA('if(prop("Status") == "Sent" or prop("Status") == "Paid", prop("Amount"), 0)')`
- `<id:invoices>`: `ADD COLUMN "Is Overdue" FORMULA('prop("Status") == "Sent" and prop("Due Date") < today()')`
- `<id:content>`: `ADD COLUMN "Is Case Study" FORMULA('if(prop("Content Type") == "Case Study" and prop("Status") == "Published" and prop("Client Approved"), 1, 0)') COMMENT '1 for a published, client-approved case study; maturity evidence.'`
- `<id:goals>`: `ADD COLUMN "Period Start" FORMULA('ifs(test(prop("Period"), "^FY[0-9]{4}$"), parseDate(substring(prop("Period"), 2, 6) + "-01-01"), test(prop("Period"), "^[0-9]{4}-Q[1-4]$"), parseDate(substring(prop("Period"), 0, 4) + ifs(substring(prop("Period"), 6, 7) == "1", "-01-01", substring(prop("Period"), 6, 7) == "2", "-04-01", substring(prop("Period"), 6, 7) == "3", "-07-01", "-10-01")), test(prop("Period"), "^[0-9]{4}-H[12]$"), parseDate(substring(prop("Period"), 0, 4) + if(substring(prop("Period"), 6, 7) == "1", "-01-01", "-07-01")))') COMMENT 'Start date parsed from Period, for sorting and date filters. Empty = Period is missing or not in the FY2026 / 2026-H1 / 2026-Q3 format.'`
- `<id:goals>`: `ADD COLUMN "Progress" FORMULA('if(empty(prop("Target")) or prop("Target") == prop("Baseline"), 0, (prop("Current") - prop("Baseline")) / (prop("Target") - prop("Baseline")))')`

## Step 4 — dependency level 2 (formulas and rollups)

- `<id:organizations>`: `ADD COLUMN "Lifetime Revenue" ROLLUP('Invoices', 'Paid Amount', 'sum')`
- `<id:organizations>`: `ADD COLUMN "Active Projects" ROLLUP('Projects', 'Is Active', 'sum')`
- `<id:organizations>`: `ADD COLUMN "Last Interaction" ROLLUP('Meetings', 'Date', 'latest_date')`
- `<id:people>`: `ADD COLUMN "Last Interaction" ROLLUP('Meetings', 'Date', 'latest_date')`
- `<id:opportunities>`: `ADD COLUMN "Open Value" FORMULA('if(prop("Stage") == "Won" or prop("Stage") == "Lost" or prop("Stage") == "Disqualified", 0, prop("Weighted Value"))')`
- `<id:opportunities>`: `ADD COLUMN "Industry" ROLLUP('Organization', 'Industry', 'show_original')`
- `<id:projects>`: `ADD COLUMN "Industry" ROLLUP('Organization', 'Industry', 'show_original')`
- `<id:projects>`: `ADD COLUMN "Progress" ROLLUP('Tasks', 'Is Done', 'average')`
- `<id:projects>`: `ADD COLUMN "Invoiced" ROLLUP('Invoices', 'Billed Amount', 'sum')`
- `<id:projects>`: `ADD COLUMN "Collected" ROLLUP('Invoices', 'Paid Amount', 'sum')`
- `<id:projects>`: `ADD COLUMN "Outcome Value" ROLLUP('Outcomes', 'Quantified Value', 'sum')`
- `<id:knowledge>`: `ADD COLUMN "Freshness" FORMULA('if(prop("Review Cycle") == "None", "Evergreen", if(empty(prop("Last Reviewed")), "Never Reviewed", if(prop("Next Review") < today(), "Stale", "Current")))')`
- `<id:services>`: `ADD COLUMN "Freshness" FORMULA('if(prop("Review Cycle") == "None", "Evergreen", if(empty(prop("Last Reviewed")), "Never Reviewed", if(prop("Next Review") < today(), "Stale", "Current")))')`
- `<id:services>`: `ADD COLUMN "Projects Delivered" ROLLUP('Projects', 'Is Delivered', 'sum')`
- `<id:services>`: `ADD COLUMN "Outcomes Documented" ROLLUP('Outcomes', 'Outcome', 'count')`
- `<id:services>`: `ADD COLUMN "Methodologies" ROLLUP('Knowledge', 'Is Methodology', 'sum')`
- `<id:services>`: `ADD COLUMN "Reusable Assets" ROLLUP('Knowledge', 'Is Reusable Asset', 'sum')`
- `<id:services>`: `ADD COLUMN "Case Studies" ROLLUP('Content', 'Is Case Study', 'sum')`
- `<id:outcomes>`: `ADD COLUMN "Client" ROLLUP('Project', 'Organization', 'show_original')`
- `<id:outcomes>`: `ADD COLUMN "Service Lines" ROLLUP('Project', 'Service Lines', 'show_unique')`
- `<id:agreements>`: `ADD COLUMN "Invoiced to Date" ROLLUP('Invoices', 'Billed Amount', 'sum')`
- `<id:invoices>`: `ADD COLUMN "Missing Organization" FORMULA('empty(prop("Organization")) and prop("Status") != "Void"') COMMENT 'Data-quality flag. Notion can''t make a relation required; an invoice without an Organization drops out of client revenue.'`

## Step 5 — dependency level 3 (formulas and rollups)

- `<id:organizations>`: `ADD COLUMN "Weighted Pipeline" ROLLUP('Opportunities', 'Open Value', 'sum')`
- `<id:projects>`: `ADD COLUMN "Collected Value" FORMULA('prop("Collected")') COMMENT 'Formula copy of the Collected rollup. Notion cannot roll up a rollup, so Service Offerings roll up this instead.'`
- `<id:services>`: `ADD COLUMN "Evidence Maturity" FORMULA('ifs(prop("Projects Delivered") >= 3 and prop("Methodologies") >= 1 and prop("Reusable Assets") >= 1 and prop("Outcomes Documented") >= 2 and prop("Case Studies") >= 1 and not empty(prop("Indicative Deliverables")) and not empty(prop("Starting Price")), "Productized", prop("Projects Delivered") >= 3 and prop("Methodologies") >= 1 and prop("Reusable Assets") >= 1 and prop("Outcomes Documented") >= 1 and not empty(prop("Indicative Deliverables")), "Standardized", prop("Projects Delivered") >= 2 and prop("Methodologies") >= 1, "Repeatable", prop("Projects Delivered") >= 1, "Custom", "Emerging")') COMMENT 'Highest stage the linked evidence supports (gates in docs/08).'`
- `<id:services>`: `ADD COLUMN "Attributed Pipeline" ROLLUP('Opportunities', 'Open Value', 'sum')`

## Step 6 — dependency level 4 (formulas and rollups)

- `<id:services>`: `ADD COLUMN "Maturity Check" FORMULA('if(empty(prop("Current Maturity")), "Not Assessed", if(ifs(prop("Current Maturity") == "Emerging", 1, prop("Current Maturity") == "Custom", 2, prop("Current Maturity") == "Repeatable", 3, prop("Current Maturity") == "Standardized", 4, 5) <= ifs(prop("Evidence Maturity") == "Emerging", 1, prop("Evidence Maturity") == "Custom", 2, prop("Evidence Maturity") == "Repeatable", 3, prop("Evidence Maturity") == "Standardized", 4, 5), "Supported", if(prop("Current Maturity") == "Standardized" or prop("Current Maturity") == "Productized", "Blocked: Insufficient Evidence", "Unverified")))') COMMENT 'Blocked = Standardized/Productized claimed without evidence.'`
- `<id:services>`: `ADD COLUMN "Attributed Revenue" ROLLUP('Projects', 'Collected Value', 'sum')`
