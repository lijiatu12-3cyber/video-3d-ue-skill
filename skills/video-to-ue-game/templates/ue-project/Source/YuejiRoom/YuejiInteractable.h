#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "YuejiInteractable.generated.h"

class UStaticMeshComponent;
class UBoxComponent;

/**
 * 一个可被"拿起—放下"的物体（本 Demo 只有棕色坐垫一个）。
 * 轴心 = 坐垫几何中心；PickBox 是用于准星射线/碰撞的简化盒。
 */
UCLASS()
class YUEJIROOM_API AYuejiInteractable : public AActor
{
	GENERATED_BODY()

public:
	AYuejiInteractable();

	UPROPERTY(VisibleAnywhere, Category = "Yueji")
	TObjectPtr<UBoxComponent> PickBox;

	UPROPERTY(VisibleAnywhere, Category = "Yueji")
	TObjectPtr<UStaticMeshComponent> Mesh;

	/** 被拿起/放下时切换碰撞，避免拿在手里挡路或挡住准星 */
	void SetHeld(bool bNowHeld);

	bool IsHeld() const { return bHeld; }

	/** 放在地面上时，中心点需要离开支撑面的高度（cm） */
	float GetRestHeight() const;

	/** 给自检/状态输出用：世界位置 */
	FVector GetDebugLocation() const { return GetActorLocation(); }

private:
	bool bHeld = false;
};
