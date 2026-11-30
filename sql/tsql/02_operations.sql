CREATE OR ALTER PROCEDURE dbo.GetRetentionContacts
 @RegionKey int = NULL, @Capacity int = 1000
AS
BEGIN
 SET NOCOUNT ON;
 IF @Capacity NOT BETWEEN 1 AND 1000 THROW 50001, 'Capacity must be 1..1000.', 1;
 -- Selected is the globally frozen policy. Regional filtering never creates new contacts.
 WITH Ranked AS (
  SELECT s.customer_key,c.region_key,s.churn_probability,s.expected_value_nzd,
   ROW_NUMBER() OVER(ORDER BY s.expected_value_nzd DESC,s.customer_key) AS contact_rank
  FROM dbo.fact_score s JOIN dbo.dim_customer c ON s.customer_key=c.customer_key
  WHERE s.selected=1 AND s.eligible=1 AND (@RegionKey IS NULL OR c.region_key=@RegionKey)
 )
 SELECT * FROM Ranked WHERE contact_rank<=@Capacity ORDER BY contact_rank;
END;
