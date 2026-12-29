## Average order value | StockPulse KPI dictionary | aov basket size spend per order
Average order value divides gross sales by distinct positive invoices. Include anonymous orders in both terms. Compare the median to the mean to check whether a few large orders dominate.

## Returns and cancellations | UCI Online Retail II and StockPulse cleaning rules | net revenue gross sales credits refund cancellation | https://doi.org/10.24432/C5CG6D
A C prefix identifies a cancelled invoice. The application counts valid negative quantities once as credits. Gross sales sum positive lines. Net sales subtract credits, which can relate to an earlier period.

## Purchase frequency | Shopify, 25 Key Ecommerce Metrics, p. 12 | loyalty repeat customers returning buyers | https://www.shopify.com/ae/blog/basic-ecommerce-metrics
Purchase frequency is the number of orders divided by the number of buyers during a period. For this dataset, restrict both counts to identified buyers. A repeat buyer has at least two distinct orders in the selected interval.

## Retention | StockPulse customer guide | retain customers improve retention loyalty
Compare repeat purchase rates over equal observation windows. Segment first-time buyers by initial purchase month, test a follow-up offer against a control group and compare later orders. An anonymous invoice cannot establish whether a buyer returned.

## Inventory turnover | Shopify, Inventory Turnover Ratio | stock turnover cogs | https://www.shopify.com/blog/inventory-turnover-ratio
Divide cost of goods sold by average inventory valued at cost over the same period. StockPulse lacks both inputs. Unit sales measure movement but cannot establish turnover.

## Reorder point | Shopify, Reorder Point Formula | replenish restock safety stock stockout lead time inventory | https://www.shopify.com/blog/reorder-point
Multiply average daily unit demand by supplier lead time in days and add safety stock. Compare that threshold with inventory position before placing an order. The sales file lacks lead times and on-hand counts.

## Pricing and margins | Shopify, Pricing Strategy Guide | price pricing discount margin markup profit profitability | https://www.shopify.com/blog/pricing-strategies
For cost-based pricing, establish full unit cost before applying a markup. Compare prices under similar demand conditions. Obtain purchase costs and fees before evaluating profitability. Revenue and cash refunded do not measure profit.

## Slow movers | StockPulse product guide | watchlist low performing weak products slow selling
The watchlist flags merchandise codes with one to five units sold in the selected window. Check launch dates, seasonality and availability before reducing prices. Products with no positive sales in the period do not appear.

## Revenue forecast | StockPulse model card | prediction linear regression accuracy rmse mae baseline
The forecast uses prior sales and calendar features. Compare the estimate with the previous month and expect larger errors for volatile products. December 2011 is incomplete and excluded from training.

## Data dictionary | StockPulse field definitions and UCI | invoice product stockcode description quantity country customer id | https://doi.org/10.24432/C5CG6D
Each row is an invoice line. Invoice groups lines into orders. StockCode identifies a product or charge and Description labels it. Quantity is signed, Price is in pounds per unit, InvoiceDate timestamps the transaction, Customer ID identifies known buyers and Country labels the market.
