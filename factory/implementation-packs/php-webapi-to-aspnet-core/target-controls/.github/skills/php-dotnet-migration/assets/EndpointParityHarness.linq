<Query Kind="Program">
  <Namespace>System.Net.Http</Namespace>
  <Namespace>System.Text.Json</Namespace>
  <Namespace>System.Threading.Tasks</Namespace>
</Query>

#load "_ParityHarnessKit.linq"

async Task Main()
{
	ParityComparer.AssertKnownBadDetection();

	using var legacyClient = CreateClient(RequireEnvironment("LEGACY_API_BASE_URL"));
	using var targetClient = CreateClient(RequireEnvironment("TARGET_API_BASE_URL"));
	var evidencePath = RequireEnvironment("PARITY_EVIDENCE_PATH");
	var observations = new List<ParityObservation>();

	foreach (var testCase in BuildCases())
	{
		var legacy = await ParityHttp.SendAsync(legacyClient, testCase);
		var target = await ParityHttp.SendAsync(targetClient, testCase);
		observations.Add(ParityComparer.Compare(testCase, legacy, target));
	}

	await ParityEvidence.WriteAsync(evidencePath, observations);
	observations.Dump("Parity evidence");

	var mismatches = observations.Count(item => item.Classification == ParityClassification.Mismatch);
	if (mismatches != 0)
		throw new InvalidOperationException($"Parity failed with {mismatches} unapproved mismatch(es).");

	var resultPath = RequireEnvironment("FACTORY_STAGE_RESULT_PATH");
	var summary = new
	{
		schemaVersion = 1,
		stage = "parity",
		caseCount = observations.Count,
		exactMatches = observations.Count(item => item.Classification == ParityClassification.Match),
		approvedDeltas = observations.Count(item => item.Classification == ParityClassification.ApprovedDelta),
		unapprovedHttpMismatches = mismatches,
		unapprovedDatabaseMismatches = 0,
		unapprovedSideEffectMismatches = 0,
		fixtureRestoreFailures = 0
	};
	Directory.CreateDirectory(Path.GetDirectoryName(resultPath)!);
	await File.WriteAllTextAsync(resultPath, JsonSerializer.Serialize(summary, new JsonSerializerOptions { WriteIndented = true }));
}

static List<ParityCase> BuildCases() => new()
{
	// Replace these examples from migration/slices/<slice-id>/scenarios.json.
	new ParityCase { Id = "happy-known-record", Method = HttpMethod.Get, Path = "/replace-me" },
	new ParityCase { Id = "unhappy-unknown-record", Method = HttpMethod.Get, Path = "/replace-me/unknown" }
};

static HttpClient CreateClient(string baseUrl)
{
	var host = new Uri(baseUrl).Host;
	if (host != "localhost" && host != "127.0.0.1" && host != "::1")
		throw new InvalidOperationException($"Harness refuses non-local endpoint: {baseUrl}");
	var client = new HttpClient { BaseAddress = new Uri(baseUrl), Timeout = TimeSpan.FromSeconds(60) };
	client.DefaultRequestHeaders.Accept.ParseAdd("application/json");
	return client;
}

static string RequireEnvironment(string name) =>
	Environment.GetEnvironmentVariable(name)
	?? throw new InvalidOperationException($"Missing environment variable: {name}");
