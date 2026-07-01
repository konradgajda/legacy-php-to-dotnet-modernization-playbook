# Old-vs-New API Comparison Harness

## Purpose

Execute equivalent requests against `LegacyApi` and `TargetApi`, then compare the observable behavior.

## C#-style pseudo-code

```csharp
public async Task<ComparisonResult> CompareAsync(ComparisonCase testCase, CancellationToken cancellationToken)
{
    using var legacyRequest = BuildRequest(testCase, target: ComparisonTarget.Legacy);
    using var targetRequest = BuildRequest(testCase, target: ComparisonTarget.Target);

    var legacyResponse = await _legacyClient.SendAsync(legacyRequest, cancellationToken);
    var targetResponse = await _targetClient.SendAsync(targetRequest, cancellationToken);

    var legacyBody = await legacyResponse.Content.ReadAsStringAsync(cancellationToken);
    var targetBody = await targetResponse.Content.ReadAsStringAsync(cancellationToken);

    var normalizedLegacy = _normalizer.Normalize(testCase, legacyResponse, legacyBody);
    var normalizedTarget = _normalizer.Normalize(testCase, targetResponse, targetBody);

    var differences = _comparer.Compare(normalizedLegacy, normalizedTarget);

    return new ComparisonResult(
        testCase.Id,
        legacyResponse.StatusCode,
        targetResponse.StatusCode,
        differences,
        Classification.FromDifferences(differences));
}
```

## Harness design notes

- separate request construction from normalization
- keep accepted-difference rules versioned and reviewable
- record raw and normalized outputs safely
- make defect triage easy from the result format
