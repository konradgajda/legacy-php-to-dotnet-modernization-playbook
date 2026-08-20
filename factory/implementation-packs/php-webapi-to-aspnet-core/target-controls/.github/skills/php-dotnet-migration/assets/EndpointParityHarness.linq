<Query Kind="Program">
  <Namespace>System.Net.Http</Namespace>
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
