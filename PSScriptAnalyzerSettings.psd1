@{
    IncludeDefaultRules = $true
    Severity            = @('Error', 'Warning')
    ExcludeRules        = @(
        # CLI interativa usa cores e spinner inline (-NoNewline)
        'PSAvoidUsingWriteHost',
        # Nomes em plural descrevem colecoes reais (Aliases, Packs, Modules)
        'PSUseSingularNouns',
        # Divida tecnica conhecida: Acquire/Release/Sanitize/Ensure/_Bootstrap
        'PSUseApprovedVerbs',
        # Convencao interna usa -DryRun e helpers Save/Set/Clear/Stop/Install
        'PSUseShouldProcessForStateChangingFunctions'
    )
}
