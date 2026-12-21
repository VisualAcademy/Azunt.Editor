namespace Azunt.Editor.Export.Html;

/// <summary>
/// Produces a restricted HTML subset suitable for Azunt.Editor document storage
/// and rendering. This is NOT a general-purpose sanitizer for arbitrary HTML,
/// and hosts must still apply authentication, authorization, CSP and upload limits.
/// </summary>
public static class EditorHtmlSanitizer
{
    /// <summary>Maximum length of both the input and the returned HTML, in UTF-16 code units.</summary>
    public const int MaxHtmlCharacters = 12_000_000;

    /// <summary>
    /// Strips unsupported elements, attributes and styles; only inline validated
    /// PNG/JPEG/GIF/WebP data images are kept. External images are intentionally
    /// removed to avoid unintended server-side requests and privacy leakage.
    /// </summary>
    public static string Sanitize(string html)
        => SanitizeCore(html, null);

    /// <summary>
    /// Explicit opt-in for host-owned image URLs. The callback must validate exact
    /// references issued by the host's image store, not merely URL prefixes.
    /// External HTTP(S) images and protocol-relative URLs are never accepted.
    /// </summary>
    public static string Sanitize(string html, Func<string, bool> isManagedImageUrl)
    {
        ArgumentNullException.ThrowIfNull(isManagedImageUrl);
        return SanitizeCore(html, isManagedImageUrl);
    }

    private static string SanitizeCore(string html, Func<string, bool>? isManagedImageUrl)
    {
        // Encoding text as HTML entities can push a valid input past the parser's
        // limit. Never hand a host a document that is too long to read back.
        var result = SafeEditorDocument.Parse(html).ToSafeHtml(isManagedImageUrl);
        if (result.Length > MaxHtmlCharacters)
            throw new ArgumentException("Sanitized HTML exceeds the 12-million-character storage limit.", nameof(html));
        return result;
    }
}
