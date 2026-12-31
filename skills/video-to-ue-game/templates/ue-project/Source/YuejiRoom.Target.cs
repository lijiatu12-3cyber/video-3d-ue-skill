using UnrealBuildTool;
using System.Collections.Generic;

public class YuejiRoomTarget : TargetRules
{
	public YuejiRoomTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.V8;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
		ExtraModuleNames.Add("YuejiRoom");
	}
}

