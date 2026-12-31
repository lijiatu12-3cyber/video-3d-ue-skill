// 悦己阅读室 Demo · 第一人称角色实现
#include "YuejiCharacter.h"
#include "YuejiInteractable.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

namespace
{
	const float kEyeHeight = 72.f;
	const float kPickReach = 270.f;
	const float kInteractCooldown = 0.28f;

	// 拿起/放下 缓动动画时长（秒）
	const float kPickAnimDur = 0.30f;
	const float kDropAnimDur = 0.26f;

	// 持握位姿（相机局部坐标）：右前下方一点、相对视线内倾约 40°，整个坐垫都在视野右下角内
	const FVector kHeldOffset(56.f, 22.f, -12.f);
	const float kHeldPitchRel = 38.f;
	const float kHeldYawOffset = -12.f;
	const float kHeldRoll = 10.f;

	FString SavedFile(const TCHAR* Name)
	{
		return FPaths::ProjectSavedDir() / Name;
	}

	FString SelfTestShotFile(const TCHAR* Name)
	{
		return FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("SelfTestShots") / Name);
	}

	void AppendLog(const FString& Path, const FString& Line)
	{
		FFileHelper::SaveStringToFile(Line + TEXT("\n"), *Path,
			FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(),
			FILEWRITE_Append);
	}
}

AYuejiCharacter::AYuejiCharacter()
{
	PrimaryActorTick.bCanEverTick = true;

	GetCapsuleComponent()->InitCapsuleSize(32.f, 84.f);

	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->bOrientRotationToMovement = false;
	Move->MaxWalkSpeed = 300.f;
	Move->MaxAcceleration = 1400.f;
	Move->BrakingDecelerationWalking = 1200.f;
	Move->GroundFriction = 8.f;
	Move->AirControl = 0.2f;
	Move->JumpZVelocity = 0.f;
	Move->bCanWalkOffLedges = true;
	Move->SetWalkableFloorAngle(50.f);
	Move->MaxStepHeight = 34.f;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(GetCapsuleComponent());
	Camera->SetRelativeLocation(FVector(0.f, 0.f, kEyeHeight));
	Camera->bUsePawnControlRotation = true;
	Camera->SetFieldOfView(88.f);
}

void AYuejiCharacter::BeginPlay()
{
	Super::BeginPlay();

	bSelfTest = FParse::Param(FCommandLine::Get(), TEXT("YuejiSelfTest"));
	bWriteState = FParse::Param(FCommandLine::Get(), TEXT("YuejiState"));
	if (bSelfTest)
	{
		FFileHelper::SaveStringToFile(TEXT(""), *SavedFile(TEXT("autotest.log")));
		IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir() / TEXT("SelfTestShots")), true);
		TestLogLine(TEXT("SELFTEST_START"));
	}

	// 兜底：等控制器就绪后再初始化输入模式
	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		bInputInitialized = true;
		SetCursorReleased(false);
	}

	SetToast(TEXT("欢迎来到悦己阅读室"), 2.6f);
}

void AYuejiCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!bInputInitialized && PC)
	{
		bInputInitialized = true;
		SetCursorReleased(false);
	}

	if (InteractCooldown > 0.f)
	{
		InteractCooldown = FMath::Max(0.f, InteractCooldown - DeltaSeconds);
	}
	if (ToastRemaining > 0.f)
	{
		ToastRemaining = FMath::Max(0.f, ToastRemaining - DeltaSeconds);
	}

	FpsSmooth = FMath::Lerp(FpsSmooth, 1.f / FMath::Max(DeltaSeconds, 1e-4f), 0.05f);

	if (bSelfTest && !bSelfTestDone)
	{
		TickSelfTest(DeltaSeconds);
	}

	UpdateAim();
	UpdateHold(DeltaSeconds);

	if (bSelfTest || bWriteState)
	{
		StateWriteTimer -= DeltaSeconds;
		if (StateWriteTimer <= 0.f)
		{
			StateWriteTimer = 0.1f;
			WriteState(DeltaSeconds);
		}
	}
}

void AYuejiCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);
	check(PlayerInputComponent);

	// 移动（WASD / 方向键）：轴映射在 Config/DefaultInput.ini（避免对按键使用 BindAxisKey）
	PlayerInputComponent->BindAxis("YuejiForward", this, &AYuejiCharacter::OnMoveForward);
	PlayerInputComponent->BindAxis("YuejiRight", this, &AYuejiCharacter::OnMoveRight);
	// 鼠标环视
	PlayerInputComponent->BindAxisKey(EKeys::MouseX, this, &AYuejiCharacter::OnTurn);
	PlayerInputComponent->BindAxisKey(EKeys::MouseY, this, &AYuejiCharacter::OnLookUp);

	PlayerInputComponent->BindKey(EKeys::E, IE_Pressed, this, &AYuejiCharacter::OnInteract);
	PlayerInputComponent->BindKey(EKeys::LeftMouseButton, IE_Pressed, this, &AYuejiCharacter::OnLeftMouse);
	PlayerInputComponent->BindKey(EKeys::Escape, IE_Pressed, this, &AYuejiCharacter::OnEscape);
}

// ------------------------------------------------------------------------------------------------
// 视角控制：直接修改控制器旋转，避开旧版 Axis 缩放的不确定性
// ------------------------------------------------------------------------------------------------
void AYuejiCharacter::OnTurn(float V)
{
	if (bCursorReleased || bSelfTest) return;
	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		FRotator R = PC->GetControlRotation();
		R.Yaw += V * MouseSensitivity * 0.18f;
		R.Roll = 0.f;
		PC->SetControlRotation(R);
	}
}

void AYuejiCharacter::OnLookUp(float V)
{
	if (bCursorReleased || bSelfTest) return;
	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		FRotator R = PC->GetControlRotation();
		// 鼠标向上 → MouseY 为正 → 抬头（Pitch 增大）；向下抬头/低头与常规 FPS 一致
		R.Pitch = FMath::Clamp(R.Pitch + V * MouseSensitivity * 0.18f, -78.f, 78.f);
		R.Roll = 0.f;
		PC->SetControlRotation(R);
	}
}

// ------------------------------------------------------------------------------------------------
// 移动：沿视线水平方向
// ------------------------------------------------------------------------------------------------
void AYuejiCharacter::OnMoveForward(float V)
{
	if (bCursorReleased) return;
	const FRotator YawRot(0.f, GetControlRotation().Yaw, 0.f);
	AddMovementInput(FRotationMatrix(YawRot).GetUnitAxis(EAxis::X), V);
}

void AYuejiCharacter::OnMoveBackward(float V)
{
	if (bCursorReleased) return;
	const FRotator YawRot(0.f, GetControlRotation().Yaw, 0.f);
	AddMovementInput(FRotationMatrix(YawRot).GetUnitAxis(EAxis::X), -V);
}

void AYuejiCharacter::OnMoveRight(float V)
{
	if (bCursorReleased) return;
	const FRotator YawRot(0.f, GetControlRotation().Yaw, 0.f);
	AddMovementInput(FRotationMatrix(YawRot).GetUnitAxis(EAxis::Y), V);
}

void AYuejiCharacter::OnMoveLeft(float V)
{
	if (bCursorReleased) return;
	const FRotator YawRot(0.f, GetControlRotation().Yaw, 0.f);
	AddMovementInput(FRotationMatrix(YawRot).GetUnitAxis(EAxis::Y), -V);
}

// ------------------------------------------------------------------------------------------------
// 交互按键
// ------------------------------------------------------------------------------------------------
void AYuejiCharacter::OnInteract()
{
	if (bCursorReleased)
	{
		SetCursorReleased(false);
		return;
	}
	HandleInteract();
}

void AYuejiCharacter::OnLeftMouse()
{
	if (bCursorReleased)
	{
		// 光标释放时，点击画面回到漫游
		SetCursorReleased(false);
		return;
	}
	HandleInteract();
}

void AYuejiCharacter::OnEscape()
{
	SetCursorReleased(!bCursorReleased);
}

void AYuejiCharacter::HandleInteract()
{
	if (InteractCooldown > 0.f) return;
	if (HoldPhase == 1 || HoldPhase == 3) return;  // 动画进行中不接受新的拿起/放下
	if (HeldItem)
	{
		DropHeld();
	}
	else
	{
		TryPick();
	}
}

void AYuejiCharacter::SetCursorReleased(bool bRelease)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC) return;

	bCursorReleased = bRelease;
	if (bRelease)
	{
		PC->bShowMouseCursor = true;
		FInputModeGameAndUI Mode;
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		Mode.SetHideCursorDuringCapture(false);
		PC->SetInputMode(Mode);
	}
	else
	{
		PC->bShowMouseCursor = false;
		FInputModeGameOnly Mode;
		Mode.SetConsumeCaptureMouseDown(true);
		PC->SetInputMode(Mode);
	}
}

void AYuejiCharacter::SetToast(const FString& Text, float Duration)
{
	ToastText = Text;
	ToastRemaining = Duration;
}

// ------------------------------------------------------------------------------------------------
// 瞄准与拾取（6 只坐垫全部可拾取：按准星命中的那只）
// ------------------------------------------------------------------------------------------------
AYuejiInteractable* AYuejiCharacter::TraceInteractable()
{
	UWorld* World = GetWorld();
	if (HeldItem || !World || !Camera) return nullptr;

	const FVector Start = Camera->GetComponentLocation();
	const FVector Dir = Camera->GetForwardVector();
	const FVector End = Start + Dir * kPickReach;

	FCollisionQueryParams Params(SCENE_QUERY_STAT(YuejiAim), false, this);
	FHitResult Hit;

	// 1) 准星直线命中坐垫 → 可拾取；若先被墙/书架/长凳挡住则不能隔空拿
	if (World->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Params))
	{
		if (AYuejiInteractable* C = Cast<AYuejiInteractable>(Hit.GetActor()))
		{
			CachedCushion = C;
			return C;
		}
		return nullptr;
	}
	// 2) 容错：准星略偏也能拿起（小球扫掠，只接受坐垫）
	if (World->SweepSingleByChannel(Hit, Start, End, FQuat::Identity, ECC_Visibility,
		FCollisionShape::MakeSphere(8.f), Params))
	{
		if (AYuejiInteractable* C = Cast<AYuejiInteractable>(Hit.GetActor()))
		{
			CachedCushion = C;
			return C;
		}
	}
	return nullptr;
}

void AYuejiCharacter::UpdateAim()
{
	bCanPick = (!HeldItem && HoldPhase == 0 && !bCursorReleased) && (TraceInteractable() != nullptr);
}

void AYuejiCharacter::ComputeHeldPose(FVector& OutLoc, FRotator& OutRot) const
{
	if (!Camera)
	{
		OutLoc = FVector::ZeroVector;
		OutRot = FRotator::ZeroRotator;
		return;
	}
	const FTransform CamT = Camera->GetComponentTransform();
	const FRotator CamRot = CamT.Rotator();
	OutLoc = CamT.TransformPosition(kHeldOffset);
	OutRot = FRotator(CamRot.Pitch + kHeldPitchRel, CamRot.Yaw + kHeldYawOffset, kHeldRoll);
}

void AYuejiCharacter::TryPick()
{
	if (HoldPhase != 0 || HeldItem || !Camera) return;

	AYuejiInteractable* C = TraceInteractable();
	if (!C)
	{
		SetToast(TEXT("对准坐垫再按 E"));
		return;
	}

	CachedCushion = C;
	C->SetHeld(true);           // 关碰撞，随后的动画每帧直接挪位置（不挂父级，方便缓动插值）
	HeldItem = C;
	HoldFromLoc = C->GetActorLocation();
	HoldFromRot = C->GetActorRotation();
	HoldAnimT = 0.f;
	HoldAnimDur = kPickAnimDur;
	HoldPhase = 1;
	HeldTime = 0.f;
	InteractCooldown = kInteractCooldown;
	SetToast(TEXT("已拿起坐垫 · 再按 E 放下"), 1.8f);
}

void AYuejiCharacter::DropHeld()
{
	if (!HeldItem || !GetWorld() || !Camera || HoldPhase != 2) return;

	UWorld* World = GetWorld();
	FRotator ViewRot = GetControlRotation();
	ViewRot.Pitch = 0.f;
	ViewRot.Roll = 0.f;
	const FVector Dir = FRotationMatrix(ViewRot).GetUnitAxis(EAxis::X);
	const FVector Eye = Camera->GetComponentLocation();

	const float Reaches[] = { 95.f, 80.f, 65.f, 55.f };
	for (float Reach : Reaches)
	{
		const FVector Cand = Eye + Dir * Reach;
		const FVector Top(Cand.X, Cand.Y, 185.f);
		const FVector Bottom(Cand.X, Cand.Y, -35.f);
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(YuejiPlace), false, this);
		Params.AddIgnoredActor(HeldItem);
		if (!World->LineTraceSingleByChannel(Hit, Top, Bottom, ECC_Visibility, Params))
		{
			continue;
		}
		if (Hit.ImpactNormal.Z < 0.6f)
		{
			continue;
		}
		const FVector Place(Hit.ImpactPoint.X, Hit.ImpactPoint.Y, Hit.ImpactPoint.Z + HeldItem->GetRestHeight() + 0.05f);
		FCollisionQueryParams OverlapParams(SCENE_QUERY_STAT(YuejiPlaceBlocked), false, this);
		OverlapParams.AddIgnoredActor(HeldItem);
		FCollisionShape Box = FCollisionShape::MakeBox(FVector(18.f, 18.f, 4.2f));
		if (World->OverlapBlockingTestByChannel(Place, FQuat::Identity, ECC_Pawn, Box, OverlapParams))
		{
			continue;
		}

		// 进入「放下」缓动：从当前持握位姿平滑落到落点（带一点抛物线弧线）
		HoldFromLoc = HeldItem->GetActorLocation();
		HoldFromRot = HeldItem->GetActorRotation();
		HoldToLoc = Place;
		HoldToRot = FRotator(0.f, ViewRot.Yaw, 0.f);
		HoldLift = 5.f;
		HoldAnimT = 0.f;
		HoldAnimDur = kDropAnimDur;
		HoldPhase = 3;
		InteractCooldown = kInteractCooldown;
		SetToast(TEXT("已放下坐垫"), 1.6f);
		return;
	}
	SetToast(TEXT("这里放不下，换个空地再试"), 1.8f);
}

// ------------------------------------------------------------------------------------------------
// 拿起/放下 缓动动画：每帧把坐垫挪到插值位姿（不用 Engine 的 Attach 瞬移）
// ------------------------------------------------------------------------------------------------
void AYuejiCharacter::UpdateHold(float Dt)
{
	if (HoldPhase == 0 || !HeldItem || !Camera) return;

	FVector TargetLoc;
	FRotator TargetRot;
	ComputeHeldPose(TargetLoc, TargetRot);

	if (HoldPhase == 1)
	{
		// 拿起： e^{-t^3} 缓出，从台面位置划一道小弧线到手中
		HoldAnimT += Dt;
		const float A = FMath::Clamp(HoldAnimT / FMath::Max(HoldAnimDur, 0.01f), 0.f, 1.f);
		const float E = 1.f - FMath::Pow(1.f - A, 3.f);
		FVector Loc = FMath::Lerp(HoldFromLoc, TargetLoc, E);
		Loc.Z += 7.f * FMath::Sin(A * PI);
		const FRotator Rot = FQuat::Slerp(HoldFromRot.Quaternion(), TargetRot.Quaternion(), E).Rotator();
		HeldItem->SetActorLocationAndRotation(Loc, Rot, false, nullptr, ETeleportType::TeleportPhysics);
		if (A >= 1.f)
		{
			HoldPhase = 2;
			HeldTime = 0.f;
		}
	}
	else if (HoldPhase == 2)
	{
		// 已持握：跟随视角，叠加轻微呼吸/摆动，让手里的坐垫「活」一点
		HeldTime += Dt;
		FVector Loc = TargetLoc;
		Loc.Z += FMath::Sin(HeldTime * 1.9f) * 1.2f;
		FRotator Rot = TargetRot;
		Rot.Pitch += FMath::Sin(HeldTime * 1.4f) * 1.4f;
		Rot.Roll += FMath::Sin(HeldTime * 1.1f + 0.6f) * 1.6f;
		HeldItem->SetActorLocationAndRotation(Loc, Rot, false, nullptr, ETeleportType::TeleportPhysics);
	}
	else if (HoldPhase == 3)
	{
		// 放下：二次缓出 + 小弧线，落在落点并摆正
		HoldAnimT += Dt;
		const float A = FMath::Clamp(HoldAnimT / FMath::Max(HoldAnimDur, 0.01f), 0.f, 1.f);
		const float E = 1.f - FMath::Pow(1.f - A, 2.2f);
		FVector Loc = FMath::Lerp(HoldFromLoc, HoldToLoc, E);
		Loc.Z += HoldLift * FMath::Sin(A * PI);
		const FRotator Rot = FQuat::Slerp(HoldFromRot.Quaternion(), HoldToRot.Quaternion(), E).Rotator();
		HeldItem->SetActorLocationAndRotation(Loc, Rot, false, nullptr, ETeleportType::TeleportPhysics);
		if (A >= 1.f)
		{
			HeldItem->SetActorLocationAndRotation(HoldToLoc, HoldToRot, false, nullptr, ETeleportType::TeleportPhysics);
			HeldItem->SetHeld(false);
			HeldItem = nullptr;
			HoldPhase = 0;
		}
	}
}

// ------------------------------------------------------------------------------------------------
// 状态输出（给外部自动化检查用，可选）
// ------------------------------------------------------------------------------------------------
void AYuejiCharacter::WriteState(float DeltaSeconds)
{
	if (!GetWorld()) return;
	const APlayerController* PC = Cast<APlayerController>(GetController());
	const FRotator Rot = PC ? PC->GetControlRotation() : FRotator::ZeroRotator;
	const AYuejiInteractable* C = CachedCushion;
	const FVector CushionPos = C ? C->GetActorLocation() : FVector::ZeroVector;
	const FString S = FString::Printf(
		TEXT("t=%.2f pos=%.1f,%.1f,%.1f yaw=%.1f pitch=%.1f held=%d canpick=%d cursor=%d fps=%.1f cushion=%.1f,%.1f,%.1f toast=%s\n"),
		GetWorld()->GetTimeSeconds(), GetActorLocation().X, GetActorLocation().Y, GetActorLocation().Z,
		Rot.Yaw, Rot.Pitch, HeldItem ? 1 : 0, bCanPick ? 1 : 0, bCursorReleased ? 1 : 0, FpsSmooth,
		CushionPos.X, CushionPos.Y, CushionPos.Z, *ToastText);
	FFileHelper::SaveStringToFile(S, *SavedFile(TEXT("demo_state.txt")),
		FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}

// ------------------------------------------------------------------------------------------------
// 自动自检（命令行加 -YuejiSelfTest 触发；结果写入 Saved/autotest.log）
// ------------------------------------------------------------------------------------------------
void AYuejiCharacter::TestLogLine(const FString& Line)
{
	AppendLog(SavedFile(TEXT("autotest.log")), FString::Printf(TEXT("[%7.2f] %s"), TestClock, *Line));
}

void AYuejiCharacter::TickSelfTest(float DeltaSeconds)
{
	TestClock += DeltaSeconds;
	TestStepTime += DeltaSeconds;
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC) return;

	auto Teleport = [this, PC](const FVector& Pos, float Yaw, float Pitch)
	{
		SetActorLocationAndRotation(Pos, FRotator(0.f, Yaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
		if (UCharacterMovementComponent* Move = GetCharacterMovement())
		{
			Move->StopMovementImmediately();
		}
		PC->SetControlRotation(FRotator(Pitch, Yaw, 0.f));
	};

	auto Advance = [this]()
	{
		++TestStep;
		TestStepTime = 0.f;
	};

	auto SnapOnce = [this](int32 Bit, const TCHAR* Name)
	{
		if (ShotMask & (1 << Bit)) return;
		ShotMask |= (1 << Bit);
		FScreenshotRequest::RequestScreenshot(SelfTestShotFile(Name), true, false);
	};

	switch (TestStep)
	{
	case 0: // 起始：入口位置，朝房间内（-Y）
		if (TestStepTime > 0.4f)
		{
			Teleport(FVector(10.f, -90.f, 96.f), -90.f, 0.f);
			TestPos0 = FVector(10.f, -90.f, 96.f);
			TestLogLine(TEXT("STEP0 spawn at entrance (10,-90) yaw -90"));
			Advance();
		}
		break;

	case 1: // 前进（-Y 方向）
		if (TestStepTime > 0.05f)
		{
			SnapOnce(0, TEXT("01_start.png"));
		}
		if (TestStepTime > 0.5f && TestStepTime < 2.0f)
		{
			OnMoveForward(1.f);
		}
		if (TestStepTime > 2.1f)
		{
			TestPos1 = GetActorLocation();
			const float Dist = TestPos0.Y - TestPos1.Y;
			TestLogLine(FString::Printf(TEXT("STEP1 forward: pos=%.1f,%.1f,%.1f moved=%.1fcm %s"),
				TestPos1.X, TestPos1.Y, TestPos1.Z, Dist, Dist > 150.f ? TEXT("PASS") : TEXT("FAIL")));
			Advance();
		}
		break;

	case 2: // 右移顶书架（+X；书架碰撞体前沿 x=142，应停在 ~110）
		if (TestStepTime < 0.15f)
		{
			Teleport(FVector(0.f, -300.f, 90.f), -90.f, 0.f);
		}
		if (TestStepTime > 0.3f && TestStepTime < 2.1f)
		{
			OnMoveRight(1.f);
		}
		if (TestStepTime > 2.2f)
		{
			CollisionXPos = GetActorLocation();
			const bool bBlocked = CollisionXPos.X > 60.f && CollisionXPos.X < 130.f && CollisionXPos.Z > 80.f && CollisionXPos.Z < 95.f;
			TestLogLine(FString::Printf(TEXT("STEP2 strafe to shelf: pos=%.1f,%.1f,%.1f blocked_by_shelf=%s %s"),
				CollisionXPos.X, CollisionXPos.Y, CollisionXPos.Z, bBlocked ? TEXT("yes") : TEXT("no"),
				bBlocked ? TEXT("PASS") : TEXT("FAIL")));
			Advance();
		}
		break;

	case 3: // 顶长凳（-X；长凳前沿 x≈-125，42cm 高不可踩上 → 应停在 ~-93）
		if (TestStepTime < 0.15f)
		{
			Teleport(FVector(-20.f, -400.f, 90.f), -90.f, 0.f);
		}
		if (TestStepTime > 0.3f && TestStepTime < 2.0f)
		{
			OnMoveLeft(1.f);
		}
		if (TestStepTime > 2.1f)
		{
			CollisionYPos = GetActorLocation();
			const bool bBlocked = CollisionYPos.X > -105.f && CollisionYPos.X < -60.f && CollisionYPos.Z < 100.f;
			TestLogLine(FString::Printf(TEXT("STEP3 walk into bench: pos=%.1f,%.1f,%.1f bench_front~-125 blocked=%s %s"),
				CollisionYPos.X, CollisionYPos.Y, CollisionYPos.Z, bBlocked ? TEXT("yes") : TEXT("no"),
				bBlocked ? TEXT("PASS") : TEXT("FAIL")));
			Advance();
		}
		break;

	case 4: // 对准坐垫：应提示可拾取（坐垫在 (-119,-372,46)）
		if (TestStepTime < 0.15f)
		{
			Teleport(FVector(95.f, -372.f, 96.f), 180.f, -28.f);
		}
		if (TestStepTime > 0.5f)
		{
			SnapOnce(1, TEXT("02_aim.png"));
		}
		if (TestStepTime > 0.8f)
		{
			TestLogLine(FString::Printf(TEXT("STEP4 aim at cushion: can_pick=%d (expect 1) %s"),
				bCanPick ? 1 : 0, bCanPick ? TEXT("PASS") : TEXT("FAIL")));
			Advance();
		}
		break;

	case 5: // 拿起（含 0.30s 缓动动画）
		if (TestStepTime > 0.2f && TestStepTime < 0.3f)
		{
			HandleInteract();
		}
		if (TestStepTime > 0.8f)
		{
			SnapOnce(2, TEXT("03_held.png"));
		}
		if (TestStepTime > 1.0f)
		{
			bTestPicked = IsHolding();
			const FVector Held = HeldItem ? HeldItem->GetActorLocation() : FVector::ZeroVector;
			TestLogLine(FString::Printf(TEXT("STEP5 pick: holding=%d cushion_pos=%.1f,%.1f,%.1f %s"),
				bTestPicked ? 1 : 0, Held.X, Held.Y, Held.Z, bTestPicked ? TEXT("PASS") : TEXT("FAIL")));
			Advance();
		}
		break;

	case 6: // 放下（含 0.26s 缓动动画）：转向房间空地（-X），应落在地面
		if (TestStepTime < 0.15f)
		{
			Teleport(FVector(95.f, -400.f, 96.f), 180.f, -30.f);
		}
		if (TestStepTime > 0.45f && TestStepTime < 0.55f)
		{
			HandleInteract();
		}
		if (TestStepTime > 0.95f)
		{
			// 低头看落地的坐垫，方便自检截图确认落点
			PC->SetControlRotation(FRotator(-48.f, 180.f, 0.f));
		}
		if (TestStepTime > 1.08f)
		{
			SnapOnce(3, TEXT("04_dropped.png"));
		}
		if (TestStepTime > 1.25f)
		{
			bTestDropped = !IsHolding();
			TestDroppedPos = CachedCushion ? CachedCushion->GetActorLocation() : FVector::ZeroVector;
			const bool bOnFloor = FMath::Abs(TestDroppedPos.Z - 4.6f) < 6.f && TestDroppedPos.X < 20.f;
			TestLogLine(FString::Printf(TEXT("STEP6 drop: holding=%d dropped_pos=%.1f,%.1f,%.1f on_floor=%s %s"),
				IsHolding() ? 1 : 0, TestDroppedPos.X, TestDroppedPos.Y, TestDroppedPos.Z,
				bOnFloor ? TEXT("yes") : TEXT("no"),
				(bTestDropped && bOnFloor) ? TEXT("PASS") : TEXT("FAIL")));
			Advance();
		}
		break;

	case 7: // 墙/花箱：从入口一路走向窗边，应被花箱挡住且始终在房间地面高度
		if (TestStepTime < 0.15f)
		{
			Teleport(FVector(0.f, -100.f, 96.f), -90.f, 0.f);
		}
		if (TestStepTime > 0.3f && TestStepTime < 3.8f)
		{
			OnMoveForward(1.f);
		}
		if (TestStepTime > 1.0f)
		{
			SnapOnce(4, TEXT("05_walk.png"));
		}
		if (TestStepTime > 3.9f)
		{
			const FVector P = GetActorLocation();
			const bool bInside = P.Y > -600.f && P.Y < -100.f && P.Z > 80.f && P.Z < 100.f;
			TestLogLine(FString::Printf(TEXT("STEP7 walk to window: pos=%.1f,%.1f,%.1f inside_room=%s %s"),
				P.X, P.Y, P.Z, bInside ? TEXT("yes") : TEXT("no"),
				bInside ? TEXT("PASS") : TEXT("FAIL")));
			Advance();
		}
		break;

	case 8: // 结束：从窗边转身回望整间屋子，截图后收尾
		if (TestStepTime < 0.1f)
		{
			PC->SetControlRotation(FRotator(-3.f, 101.f, 0.f));
		}
		if (TestStepTime > 0.45f)
		{
			SnapOnce(5, TEXT("06_end.png"));
			TestLogLine(FString::Printf(TEXT("SELFTEST_DONE clock=%.2f fps=%.1f"), TestClock, FpsSmooth));
			bSelfTestDone = true;
			TestStep = 9;
		}
		break;

	default:
		break;
	}
}
