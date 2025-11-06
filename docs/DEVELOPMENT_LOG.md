# Flight Operations Project - Development Log

## Quick Project Overview
**What I'm building:** A predictive simulation platform for airline operations using 2023 flight data
**Why:** To practice and apply my skills in a business environment. Also to dig into what I learned through the Hackathon and expand on it, with a focus on simulation.
---

## Phase 1: Getting to Know the Data

### Topic: Data Exploration
**Dates:** October 28, 2025  
**Time spent:** About 3+ hours

#### First Look at the Data
**Today's goal:** Understand what data I'm working with and spot any issues before building anything

##### What I Found:

**Airports Data**
- 364 airports across the US
- Clean data with no missing values
- Has coordinates which will be great for maps (if I have enough time I can add deck.gl maps)

**Weather Data**
- Daily weather for every airport for all of 2023
- 132,860 records
- Temperatures from -39°C to 42°C
- Some high rainfall numbers, up to 571mm in one day

**Flight Data**
*Consistency:* All 12 months have exactly the same format - 24 columns each
*Monthly volumes:* Around 500,000-600,000 flights per month
*Total for 2023:* About 6.8 million flights

**Data quality issues found:**
- Some missing days of the week (2-32 per month)
- Missing airline names (3-37 per month)
- Missing airport codes (7-39 per month)
- Some aircraft models missing

**Delay ranges make sense:**
- Departure delays: -99 minutes (early) to 3,786 minutes (over 2 days late)
- Most flights are on time or slightly early
- Aircraft age: 1 to 57 years old

**Cancelled Flights Data**
- Much smaller datasets (1,384 to 16,826 per month)
- When flights are cancelled, all the delay columns show zeros (which makes sense)
- About 1-2% of flights get cancelled each month

**Maintenance Data**
- 11,446 maintenance events
- Shows maintenance happening 2 days before to 2 days after flights
- Different types of maintenance (19 categories)
- **Problem:** No direct way to match these to specific flights by tail number
- **Solution:** Look at patterns - like "what happens to flights 2 days after engine maintenance?"

##### Thoughts:

**What's working well:**
- Data is consistent across all 12 months
- Weather data lines up perfectly with flight dates
- The ranges all make logical sense

**What needs work:**
- Need to handle those missing values with the medallion pipeline
- Figuring out how to connect maintenance data to flights
- Some extreme delay values might be data errors

**How I'll connect everything:**
- Flights + Weather: Use airport codes and dates
- Flights + Airports: Easy - just match airport codes  
- Flights + Maintenance: This is the hard one - I'll use timing patterns since there's no direct link (need to test this first)

---

## What's Next

### Phase 2: Data Cleaning & Quality
**My plan:**
1. Figure out the maintenance connection puzzle
2. Start modifying the original rules for the medallion pipeline to fit the new maintenance datasets
3. Start the medallion pipeline

### Key Decisions I Made:
1. **Get creative with maintenance data** - use timing patterns since direct matching isn't possible
2. **Keep the original data safe** while I clean it up

---

## Notes to Myself

**Code stuff I did:**
- Used pandas to look at all 24 files (12 flight months + 12 cancelled months)
- Checked that every month had the same columns before moving forward
- Made notes about what data ranges are realistic

**Business thinking:**
- Real delays can be up to 60 hours - need to account for that
- Maintenance predictions will have to work without perfect data
- Weather will probably be a big factor in delays

---

## Phase 2: Getting the Raw Data In (Bronze Layer)

### Topic: Building the Foundation for Predictive Modeling
**Dates:** November 2-3, 2025  
**Time spent:** 3 hours over a couple days

#### Setting Up for Future Simulations
**Goal:** Get all the raw data loaded while thinking about how it'll be used for predictive modeling later

**What I did:**
- Loaded all CSV files into SQLite with source tracking
- Made sure to preserve everything exactly as-is for auditability
- Thought about which fields would be important for delay prediction

**Data volumes loaded:**
- **Flight data:** 6.7 million rows - perfect for training ML models
- **Cancelled flights:** 104,000 rows - important for understanding disruption patterns
- **Weather data:** Daily records for each airport - key for weather-delay correlations
- **Airports:** 364 airports with coordinates - great for geographic analysis

**Hackathon connection:** This follows the medallion architecture exactly as specified in the hackathon instructions, but I'm already thinking about how to extend it for simulation capabilities

**Problems I solved:**
- Column name mismatches between files and expected schema
- Combining 12 months of data efficiently
- Making sure the pipeline could handle the scale needed for ML training

---

## Phase 3: Cleaning Data & Building QA (Silver Layer)

### Topic: Data Quality for Reliable Predictions
**Dates:** November 3, 2025  
**Time spent:** About 4 hours

#### Building Trustworthy Data for Modeling
**Goal:** Clean the data and implement quality checks so the predictive models can be reliable

**Why this matters for simulations:**
- Bad data = bad predictions
- Need to know exactly what data quality issues exist
- Quarantine system lets me track patterns in data problems

**implemented the 7 QA rules already set by the Hackathon:**
1. **Missing day of week** - temporal patterns are crucial for simulations
2. **Missing airline** - need to know who operated each flight  
3. **Missing airports** - geographic analysis depends on this
4. **Missing aircraft model** - fleet composition affects operations
5. **Bad tail numbers** - aircraft tracking is important
6. **Duplicate records** - can't have double-counting in simulations

**What the QA found:**
- **Regular flights:** Only 0.03% bad data
- **Cancelled flights:** 17% bad data
- **Big insight:** 15,505 cancelled flights had wrong tail numbers

**Silver layer transformations:**
- Standardized column names for consistency
- Proper data types for analysis (dates as dates, numbers as numbers)
- Added timestamps for tracking data freshness
- Ready for feature engineering in the gold layer

**Perfect data integrity:** 6,830,357 good records + 17,851 bad records = 6,848,208 total

---

## What's Next - Building the Simulation Platform

### Phase 4: Gold Layer
1. **Feature engineering** - Create ML-ready features from silver data
2. **Delay prediction models** - Start with basic then move to advanced
3. **Scenario simulation framework** - Build the "what-if" analysis engine

### Simulation capabilities to build:
- **Weather impact modeling** - How do different weather conditions affect delays?
- **Route optimization** - What if we changed flight schedules?
- **Fleet allocation** - How does aircraft age affect operations?
- **Cost analysis** - What's the financial impact of different scenarios?


---

## Phase 4: Feature Engineering (Gold Layer)

### Topic: Building the Gold Layer & Hitting Scaling Limits

**Dates:** November 3-4, 2025
**Time spent:** 10 hours across both days

#### Goal

Create the gold layer with engineered features for ML + simulation (delay categories, aircraft age buckets, weather flags, distance calculations, costs)

#### What happened

Spent both days writing the gold-layer SQL and trying to join and transform everything in SQLite, including:

* Flight status logic
* Delay buckets + boolean flags
* Distance haversine formula
* Weather condition classification
* Estimated passenger counts
* Cost estimation logic
* Holiday tagging & quarter logic

**Result:**
Ran into repeated SQL failures and performance issues. Query complexity was too high for SQLite at this scale (6.8M rows). Debugged multiple syntax issues and type-casting problems.

After two days of iteration, realized SQLite just isn't the right engine for this analytic and simulation workload.

#### Key Problem Discovered

SQLite works great for ingestion and cleaning, but:

* Recursive feature SQL was breaking
* Complex joins + window logic were slow
* Limited date functions
* No execution planner for heavy analytical queries
* Memory blowups on feature engineering joins

**Insight:**
My gold-layer plan is valid — the database choice isn't.

This is a predictive simulation system, not a notebook project.
I need a real analytical engine.

#### Decision

Move the pipeline to **PostgreSQL** instead of SQLite.

* Better SQL support
* Indexing & performance at 7M+ rows
* Works with Python + VSCode
* Can scale for ML and the future React dashboard

**Plan:**
Replace SQLite driver, create a new Postgres DB, rerun bronze → silver → gold. Keep SQLite until validation.

Realized I don't need Docker right now — local Postgres is enough to move forward.

---

### Thoughts

**What worked**

* The gold feature logic itself makes sense
* The engineering approach is solid
* Learned exactly where SQLite breaks down

**What didn’t**

* Trying to force SQLite past its intended purpose
* Lost time debugging errors that were really engine limitations

**Lesson**
Validate infrastructure assumptions earlier when scale matters.
Tools matter — don’t fight them.

---

### What's Next

1. Install Postgres locally on Windows
2. Update SQLAlchemy engine
3. Re-run ETL into Postgres
4. Validate counts + performance
5. Re-run gold layer SQL successfully
6. Begin ML modeling once gold table is stable

**Short-term win:** infrastructure upgrade
**Long-term payoff:** faster experimentation + scalable simulation engine

---



