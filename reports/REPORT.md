# StockPulse Lite | Retail performance review

**November led sales in both full autumn seasons.** Gross sales reached £1,503,866.78 in November 2011, up 2.7% from £1,464,293.14 in November 2010. Use October to review supplier lead times and promotional plans. Two seasons cannot establish a stable annual pattern. The last nine days observed in December 2011 cannot represent the whole month.

## What drove the totals?

Between 1 December 2009 and 9 December 2011, 40,077 distinct sale invoices generated £20,476,260.43 gross. Negative lines reduced this by £1,462,424.18 to **£19,013,836.25 net**. Credits may relate to earlier purchases and include adjustments. No profit or stock balance can be derived.

The UK contributed 85.0% of gross revenue. Inspect other markets individually using the country filter because aggregate performance mostly reflects the UK. Of 5,878 identified buyers, 4,255 (72.4%) placed multiple orders. This measures activity during the entire observation period. Anonymous lines and unequal follow-up time limit conclusions about loyalty.

## Merchandise

| Code | Latest label | Gross sales |
|---|---|---:|
|22423|Regency Cakestand 3 Tier|£330,590.32|
|85123A|Cream Hanging Heart T-Light Holder|£257,724.71|
|85099B|Jumbo Bag Red Retrospot|£180,569.34|

The cakestand sold 26,478 units. Compare its monthly sales with available supplier records before ordering. Manual (£339,226.24) and DOTCOM postage (£309,854.11) would distort merchandise rankings. Restricting product views to codes beginning with digits is an approximate classification. Labels can change over time.

Codes 85070, 84962 and 84967A each sold three units. The watchlist flags one to five units over the chosen interval. Check launch dates, discontinued ranges and availability before discounting. Products with no sale in the interval are outside this list.

## Seasonal demand and unusual invoices

Paper Chain Kit 50’s Christmas (22086) rose from 1,214 units in September to 7,235 in November 2010. The same months in 2011 rose from 2,103 to 7,898. Review lead times before September. The pattern is consistent with holiday demand, but sales alone cannot reveal lost sales or available stock. See the [seasonal comparison and correlation heatmap](seasonality.png).

Average gross order value was £510.92. The median was £302.22 and the 90th percentile was £929.40. Large invoices skew the mean upward. On 9 December 2011, invoice 581483 recorded 80,995 units of 23843 for £168,469.60. C581484 reversed the entire amount that day. Likewise, invoice 541431 and C541433 offset £77,183.60 for code 23166 on 18 January 2011. Both pairs illustrate why gross units can exaggerate apparent demand. For the leading cakestand, £16,545.30 of credits reduced £330,590.32 gross to £314,045.02 net.

## Cleaning decisions

The input contained 1,067,371 invoice lines, including 243,007 missing customer IDs and 4,382 absent descriptions. Remove 34,335 exact duplicates, acknowledging that legitimate repeated lines may be lost. Exclude another 6,020 malformed, zero-quantity, nonpositive-price or inconsistent cancellation lines. Retain 1,027,016 lines. Keep negative quantities as credits once, including C invoices. Compute line values in pennies by rounding quantity times unit price. Use the most recent known description per code. Keep anonymous sales in totals and exclude them from buyer counts. Extreme valid values remain because there is no documented correction. See [the 12 plots](analysis.png).

## Forecast validation

Use all sale codes, including service codes, for the pooled model. For each month after a code's first sale, fill absent sales with zero. Use the preceding month, three-month mean, last monthly change, time index and annual sine and cosine. Fit 60,296 examples through May 2011. Evaluate 27,924 code-months in June–November with actual prior months available at each prediction date. Clip negative estimates at zero.

| Estimator | MAE | RMSE | R² |
|---|---:|---:|---:|
|Previous month|£110.87|£572.01|0.499|
|Linear regression|£136.53|£555.42|0.528|

Regression reduced the penalty from large misses but increased average absolute error by £25.66. Use the previous month when absolute error matters most. New products lack history. Zero-filled months may indicate stockouts. The app serves precomputed December 2011 estimates after refitting through November. These are historical exercises with no present-day forecasting claim.

## Demonstration

Filter to one country, change the chart to orders and inspect the difference between gross and net. Sort products by units and export the watchlist. Compare the cakestand estimate with November. Ask “Which products generated the most revenue in Q3 2011?” and then “What is purchase frequency?” Explain how SQL produces the first answer and the cited passage supports the second.
