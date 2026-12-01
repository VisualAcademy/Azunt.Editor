namespace Azunt.Editor.Models;

/// <summary>Host-defined command shown in the editor menu or quick toolbar.</summary>
public sealed class EditorCustomCommand
{
    public string Id { get; set; } = string.Empty;
    public string Label { get; set; } = string.Empty;
    /// <summary>File, Edit, Insert, Format, Table, Tools or Export.</summary>
    public string Group { get; set; } = "Tools";
    /// <summary>Menu, Toolbar (adaptive quick row), or PinnedToolbar (always-visible wrapping row).</summary>
    public string Placement { get; set; } = "Menu";
    /// <summary>Optional native print action (preview or print), for Toolbar or PinnedToolbar.
    /// Runs synchronously in the browser instead of invoking a host callback.</summary>
    public string? BuiltInCommand { get; set; }
    /// <summary>Optional short text/symbol for commands placed on the quick toolbar.</summary>
    public string? Icon { get; set; }
    /// <summary>Optional built-in SVG icon name for Toolbar buttons: printer, file-pdf, file-excel, file-word.
    /// Menus and PinnedToolbar keep the full label; unknown names fall back to Icon or Label.</summary>
    public string? IconName { get; set; }
    /// <summary>Positive values retain this Toolbar command ahead of ordinary quick controls when space is limited.
    /// Higher values take precedence; extremely narrow widths still use the existing menus.</summary>
    public int ToolbarPriority { get; set; }
    /// <summary>Disable this command when the editor is read-only.</summary>
    public bool RequiresEdit { get; set; }
    /// <summary>Capture an insertion bookmark before invoking a host command. Implies RequiresEdit.</summary>
    public bool CaptureSelection { get; set; }
}
