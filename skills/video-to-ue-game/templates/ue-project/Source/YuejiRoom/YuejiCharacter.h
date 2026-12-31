#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "YuejiCharacter.generated.h"

class UCameraComponent;
class AYuejiInteractable;

/**
 * 第一人称角色：鼠标环视 + WASD 移动 + E/左键 拿起/放下坐垫（带缓动动画）。
 * 运行参数 -YuejiSelfTest 时会跑一遍自动自检（移动、碰撞、拿起、放下），结果写到 Saved/autotest.log。
 */
UCLASS()
class YUEJIROOM_API AYuejiCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AYuejiCharacter();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

	// ---- HUD 查询接口
	bool IsHolding() const { return HeldItem != nullptr; }
	bool CanPickNow() const { return bCanPick && HeldItem == nullptr && !bCursorReleased; }
	bool IsCursorReleased() const { return bCursorReleased; }
	const FString& GetToastText() const { return ToastText; }
	float GetToastRemaining() const { return ToastRemaining; }

	UPROPERTY(VisibleAnywhere, Category = "Yueji")
	TObjectPtr<UCameraComponent> Camera;

private:
	// ---- 输入回调
	void OnMoveForward(float V);
	void OnMoveBackward(float V);
	void OnMoveRight(float V);
	void OnMoveLeft(float V);
	void OnTurn(float V);
	void OnLookUp(float V);
	void OnInteract();
	void OnEscape();
	void OnLeftMouse();

	// ---- 交互
	void UpdateAim();
	AYuejiInteractable* TraceInteractable();
	void TryPick();
	void DropHeld();
	void SetToast(const FString& Text, float Duration = 1.8f);
	void SetCursorReleased(bool bRelease);
	void HandleInteract();

	// ---- 拿起/放下 缓动动画（0=无, 1=拿起中, 2=已持握, 3=放下中）
	void UpdateHold(float Dt);
	void ComputeHeldPose(FVector& OutLoc, FRotator& OutRot) const;

	// ---- 输出/自检
	void WriteState(float DeltaSeconds);
	void TickSelfTest(float DeltaSeconds);
	void TestLogLine(const FString& Line);

	UPROPERTY()
	TObjectPtr<AYuejiInteractable> HeldItem;

	UPROPERTY()
	TObjectPtr<AYuejiInteractable> CachedCushion;

	FString ToastText;
	float ToastRemaining = 0.f;
	bool bCanPick = false;
	bool bCursorReleased = false;
	float InteractCooldown = 0.f;
	float StateWriteTimer = 0.f;
	float FpsSmooth = 60.f;
	float MouseSensitivity = 1.0f;
	bool bInputInitialized = false;
	bool bWriteState = false;

	// 持握动画状态
	int32 HoldPhase = 0;
	float HoldAnimT = 0.f;
	float HoldAnimDur = 0.3f;
	FVector HoldFromLoc = FVector::ZeroVector;
	FRotator HoldFromRot = FRotator::ZeroRotator;
	FVector HoldToLoc = FVector::ZeroVector;
	FRotator HoldToRot = FRotator::ZeroRotator;
	float HoldLift = 0.f;
	float HeldTime = 0.f;

	// ---- 自检状态机
	bool bSelfTest = false;
	bool bSelfTestDone = false;
	int32 TestStep = 0;
	float TestStepTime = 0.f;
	float TestClock = 0.f;
	FString TestReport;
	// 记录值
	FVector TestPos0 = FVector::ZeroVector;
	FVector TestPos1 = FVector::ZeroVector;
	FVector CollisionXPos = FVector::ZeroVector;
	FVector CollisionYPos = FVector::ZeroVector;
	bool bTestPicked = false;
	bool bTestDropped = false;
	FVector TestDroppedPos = FVector::ZeroVector;
	float TestPickAimTime = 0.f;
	bool bTestAimBefore = false;
	int32 ShotMask = 0;
};
