namespace GoldenMigration.Compatibility;

public static class LegacyPaging
{
    public const string MigrationId = "golden-001";
    public const string LegacyBehavior = "Non-positive pages are normalized to page one.";
    public const string Owner = "Factory owner";
    public const string TestReference = "GoldenMigration.Architecture.Tests";
    public const string RemovalCriterion = "All clients use the target paging contract.";
}
