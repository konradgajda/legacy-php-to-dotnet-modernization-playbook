<Query Kind="Program">
  <Namespace>System.Net.Http</Namespace>
  <Namespace>System.Text.Json</Namespace>
  <Namespace>System.Threading.Tasks</Namespace>
</Query>

#load "_ParityHarnessKit.linq"

// Fill the endpoint-specific methods below. Required order for each fixture:
// T0 -> legacy call -> legacy state -> restore T0
// T0 -> target call -> target state -> restore T0 in finally

async Task Main()
{
	ParityComparer.AssertKnownBadDetection();
	EnsureLocalOnly();

	var original = await SnapshotAsync();
	try
	{
		var legacyHttp = await CallLegacyAsync();
		var legacyState = await SnapshotAsync();

		await RestoreAsync(original);
		var targetHttp = await CallTargetAsync();
		var targetState = await SnapshotAsync();

		CompareHttp(legacyHttp, targetHttp);
		CompareDatabaseState(legacyState, targetState);

		var resultPath = Environment.GetEnvironmentVariable("FACTORY_STAGE_RESULT_PATH")
			?? throw new InvalidOperationException("Missing FACTORY_STAGE_RESULT_PATH");
		var summary = new
		{
			schemaVersion = 1,
			stage = "parity",
			caseCount = 1,
			exactMatches = 1,
			approvedDeltas = 0,
			unapprovedHttpMismatches = 0,
			unapprovedDatabaseMismatches = 0,
			unapprovedSideEffectMismatches = 0,
			fixtureRestoreFailures = 0
		};
		Directory.CreateDirectory(Path.GetDirectoryName(resultPath)!);
		await File.WriteAllTextAsync(resultPath, JsonSerializer.Serialize(summary, new JsonSerializerOptions { WriteIndented = true }));
	}
	finally
	{
		await RestoreAsync(original);
	}
}

static void EnsureLocalOnly()
{
	foreach (var name in new[] { "LEGACY_API_BASE_URL", "TARGET_API_BASE_URL" })
	{
		var value = Environment.GetEnvironmentVariable(name)
			?? throw new InvalidOperationException($"Missing environment variable: {name}");
		var host = new Uri(value).Host;
		if (host != "localhost" && host != "127.0.0.1" && host != "::1")
			throw new InvalidOperationException($"Write harness refuses non-local endpoint: {value}");
	}
}

static Task<object> SnapshotAsync() =>
	throw new NotImplementedException("Query every affected row/file/side effect into a deterministic snapshot.");

static Task RestoreAsync(object snapshot) =>
	throw new NotImplementedException("Restore T0 and verify restoration before the next call.");

static Task<ApiObservation> CallLegacyAsync() =>
	throw new NotImplementedException("Call legacy using owner-supplied sanitized fixture data.");

static Task<ApiObservation> CallTargetAsync() =>
	throw new NotImplementedException("Call target with the same logical T0 request.");

static void CompareHttp(ApiObservation legacy, ApiObservation target) =>
	throw new NotImplementedException("Use ParityComparer with an explicit ParityCase.");

static void CompareDatabaseState(object legacyState, object targetState) =>
	throw new NotImplementedException("Compare canonical state and explicitly handle generated IDs/timestamps.");
