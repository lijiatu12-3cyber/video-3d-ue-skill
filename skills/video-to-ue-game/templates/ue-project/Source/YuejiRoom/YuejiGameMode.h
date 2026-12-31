#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "YuejiGameMode.generated.h"

/**
 * 游戏模式：指定角色与 HUD；并在 BeginPlay 里做兜底——如果地图里缺房间/碰撞/坐垫/灯光/出生点，
 * 就从 /Game/YuejiRoom 资源自动补齐，保证任何情况下都能直接运行。
 */
UCLASS()
class YUEJIROOM_API AYuejiGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AYuejiGameMode();

	virtual void BeginPlay() override;

private:
	void EnsureWorld();
};
