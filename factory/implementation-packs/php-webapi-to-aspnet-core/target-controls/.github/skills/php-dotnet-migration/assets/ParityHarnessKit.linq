<Query Kind="Program">
  <Namespace>System.Diagnostics</Namespace>
  <Namespace>System.Net.Http</Namespace>
  <Namespace>System.Text</Namespace>
  <Namespace>System.Text.Json</Namespace>
  <Namespace>System.Text.Json.Nodes</Namespace>
  <Namespace>System.Threading.Tasks</Namespace>
</Query>

void Main() { }

public enum ParityClassification { Match, ApprovedDelta, Mismatch }
public enum BodyComparison { CanonicalJson, ExactText, StatusOnly }

public sealed class ParityCase
{
	public string Id { get; init; } = "";
	public HttpMethod Method { get; init; } = HttpMethod.Get;
	public string Path { get; init; } = "";
	public HttpContent? Content { get; init; }
	public BodyComparison BodyComparison { get; init; } = BodyComparison.CanonicalJson;
	public string? ApprovedDeltaId { get; init; }
	public int? ExpectedLegacyStatus { get; init; }
	public int? ExpectedTargetStatus { get; init; }
}

public sealed class ApiObservation
{
	public int StatusCode { get; init; }
	public string ContentType { get; init; } = "";
	public string Body { get; init; } = "";
	public double ElapsedMilliseconds { get; init; }
}

public sealed class ParityObservation
{
	public string CaseId { get; init; } = "";
	public ParityClassification Classification { get; init; }
	public string Reason { get; init; } = "";
	public string? ApprovedDeltaId { get; init; }
	public ApiObservation Legacy { get; init; } = new();
	public ApiObservation Target { get; init; } = new();
}

public static class ParityHttp
{
	public static async Task<ApiObservation> SendAsync(HttpClient client, ParityCase testCase)
	{
		using var request = new HttpRequestMessage(testCase.Method, testCase.Path);
		request.Content = testCase.Content;
		var stopwatch = Stopwatch.StartNew();
		using var response = await client.SendAsync(request);
		var body = await response.Content.ReadAsStringAsync();
		stopwatch.Stop();
		return new ApiObservation
		{
			StatusCode = (int)response.StatusCode,
			ContentType = response.Content.Headers.ContentType?.MediaType ?? "",
			Body = body,
			ElapsedMilliseconds = stopwatch.Elapsed.TotalMilliseconds
		};
	}
}

public static class ParityComparer
{
	public static ParityObservation Compare(ParityCase testCase, ApiObservation legacy, ApiObservation target)
	{
		var sameStatus = legacy.StatusCode == target.StatusCode;
		var sameBody = testCase.BodyComparison switch
		{
			BodyComparison.CanonicalJson => NormalizeJson(legacy.Body) == NormalizeJson(target.Body),
			BodyComparison.ExactText => legacy.Body == target.Body,
			BodyComparison.StatusOnly => true,
			_ => false
		};

		if (sameStatus && sameBody)
			return Result(testCase, legacy, target, ParityClassification.Match, "Match");

		var approved = testCase.ApprovedDeltaId is not null
			&& testCase.ExpectedLegacyStatus == legacy.StatusCode
			&& testCase.ExpectedTargetStatus == target.StatusCode;
		if (approved)
			return Result(testCase, legacy, target, ParityClassification.ApprovedDelta, "Approved delta");

		return Result(testCase, legacy, target, ParityClassification.Mismatch,
			sameStatus ? "Body mismatch" : "Status mismatch");
	}

	public static void AssertKnownBadDetection()
	{
		var testCase = new ParityCase { Id = "known-bad-self-test" };
		var legacy = new ApiObservation { StatusCode = 200, Body = "{\"value\":1}" };
		var target = new ApiObservation { StatusCode = 200, Body = "{\"value\":2}" };
		if (Compare(testCase, legacy, target).Classification != ParityClassification.Mismatch)
			throw new InvalidOperationException("Comparator did not reject the controlled known-bad result.");
	}

	public static string NormalizeJson(string value)
	{
		if (string.IsNullOrWhiteSpace(value)) return "";
		try
		{
			var node = JsonNode.Parse(value);
			return node is null ? value.Trim() : NormalizeNode(node).ToJsonString();
		}
		catch (JsonException)
		{
			return value.Trim();
		}
	}

	private static JsonNode NormalizeNode(JsonNode node)
	{
		if (node is JsonObject sourceObject)
		{
			var targetObject = new JsonObject();
			foreach (var property in sourceObject.OrderBy(item => item.Key, StringComparer.Ordinal))
				targetObject[property.Key] = property.Value is null ? null : NormalizeNode(property.Value);
			return targetObject;
		}
		if (node is JsonArray sourceArray)
		{
			var targetArray = new JsonArray();
			foreach (var item in sourceArray)
				targetArray.Add(item is null ? null : NormalizeNode(item));
			return targetArray;
		}
		return node.DeepClone();
	}

	private static ParityObservation Result(
		ParityCase testCase,
		ApiObservation legacy,
		ApiObservation target,
		ParityClassification classification,
		string reason) => new()
	{
		CaseId = testCase.Id,
		Classification = classification,
		Reason = reason,
		ApprovedDeltaId = testCase.ApprovedDeltaId,
		Legacy = legacy,
		Target = target
	};
}

public static class ParityEvidence
{
	public static async Task WriteAsync(string path, IReadOnlyCollection<ParityObservation> observations)
	{
		var directory = Path.GetDirectoryName(path);
		if (!string.IsNullOrWhiteSpace(directory)) Directory.CreateDirectory(directory);
		var json = JsonSerializer.Serialize(observations, new JsonSerializerOptions { WriteIndented = true });
		await File.WriteAllTextAsync(path, json, Encoding.UTF8);
	}
}
