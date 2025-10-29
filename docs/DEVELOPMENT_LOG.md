# Flight Operations Project - Development Log

## Quick Project Overview
**What I'm building:** A smart system that predicts flight delays, maintenance issues, and profitable routes using real airline data
**Why:** To practice and apply my skills in a business environment. Also to dig into what I learned through the Hackathon and expand on it.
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