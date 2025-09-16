Exact prompts used with AI tools

1. Can you help me build a scraper that scrapes fangraphs--the board for players' core metrics please?
2. To help improve accuracy, would you like me to provide any of the site's architecture for you to reference? If so, how can I do that?
3. Here's the hitters’ .html file. I'll add the pitchers .html file shortly
4. Here's the pitchers’ .html file. Now, can you help build me a web scraper that can extract the core 5. metrics for prospects please?
5. Can you write the program so that I can copy and paste it into a google colab cell?
6. The scraper works! Now, can you make sure that the scraper demonstrates the following concepts and explain how? # 1. Data Quality Assurance - Validation rules for scraped data # 2. Respectful Scraping - Implement exponential backoff - Retry limit # 3. Business Logic - Data transformation pipeline, even if very basic (we’ll cover data transformation in more detail later, for now, just ask the LLM to help you with transformation) - Value-added calculations or insights - Export in a single format (CSV, JSON) or output to a folder (e.g., /images)
7. The trend score is the same for every player. Can you make it so that this score varies depending on the core metrics collected on the players? A higher score should be representative of a more promising prospect.
8. Also, the age_level column has been left blank. Can you make this metric function properly please? Make it a score representative of years based on how the age of the prospect compares to that of the competition they are facing.
9. The trend score works! We decided that we no longer want the age_level column. Can you delete it and any relevant code along with it please?
10. Let's clean up the output a bit more. Please don't include the source_url or the scrapped_at time in every column. Instead, put those in their own rose at the bottom of the chart. Also, please limit the amount of decimal places in the trend_score to the thousandth's place.
11. Cool, the output looks great. Now, let's work on the user flow. I am not interested in using mode A -- can you delete that and any relevant code please? Also, for mode b, can you make it so that the user simply enters "bat" or "pitch" in the output itself instead of having to adjust the program? The corresponding url could then be selected in the program by an if statement depending on which position the user picks.
12. Nice, it works just as intended. Now, I want to add a feature where the user enters the three letter abbreviation for a team name (e.g. bos = boston red sox, det = detroit tigers), and the scraper will filter prospects for that organization. So if a user wanted data on players from the red sox, they would enter "BOS" in the output field, and the program would return data on prospects only in the Red Sox system. Is this technically feasible? If so, could you implement this into the program for me? 
13. This is a good start; it correctly filters by mlb organization. However, it only includes data for prospects listed in fangraphs’ top 100 list when filtering by organization (when I filtered for boston pitchers I only got 3 results). Could you make it so that even if the prospects are not in fangraphs' top 100, the program still returns a full page of prospects from the desired organization?

What code was AI-generated vs human-written?
-->All the code is AI-generated
Bugs found in AI suggestions and fixes:
-->None
Performance comparisons:
-->N/a

