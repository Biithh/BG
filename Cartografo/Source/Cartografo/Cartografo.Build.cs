using UnrealBuildTool;

public class Cartografo : ModuleRules
{
    public Cartografo(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] {
            "Core", "CoreUObject", "Engine", "InputCore", "Json", "JsonUtilities", "UMG", "Slate", "SlateCore", "ProceduralMeshComponent", "RenderCore", "RHI" });
        PublicIncludePaths.Add(ModuleDirectory);
    }
}
