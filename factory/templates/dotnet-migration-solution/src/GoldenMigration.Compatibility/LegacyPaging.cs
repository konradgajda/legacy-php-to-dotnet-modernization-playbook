namespace GoldenMigration.Compatibility;

public static class LegacyPaging
{
    public const string MigrationId = "golden-001";
    public const string LegacyBehavior = "Non-positive pages are normalized to page one.";
    public const string Owner = "Factory owner";
    public const string TestReference = "GoldenMigration.Architecture.Tests";
    public const string RemovalCriterion = "All clients use the target paging contract.";

    public static (int Page, int PerPage) Normalize(int page, int perPage) =>
        (Math.Max(page, 1), Math.Clamp(perPage, 1, 100));
}
