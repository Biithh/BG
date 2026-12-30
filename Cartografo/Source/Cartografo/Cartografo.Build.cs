using UnrealBuildTool;

public class Cartografo : ModuleRules
{
    public Cartografo(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        bUseUnity = false;      // cada fichero por su cuenta: varios repiten nombres en su espacio anónimo
        PublicDependencyModuleNames.AddRange(new[] {
            "Core", "CoreUObject", "Engine", "InputCore", "Json", "JsonUtilities", "UMG", "Slate", "SlateCore", "ProceduralMeshComponent", "RenderCore", "RHI" });
        PublicIncludePaths.Add(ModuleDirectory);
    }
}
