// 悦己阅读室 Demo · 游戏模式：角色/HUD 指定 + 运行时兜底组装场景
#include "YuejiGameMode.h"
#include "YuejiCharacter.h"
#include "YuejiHUD.h"
#include "YuejiInteractable.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/PointLight.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerStart.h"
#include "Kismet/GameplayStatics.h"
#include "PhysicsEngine/BodySetup.h"

AYuejiGameMode::AYuejiGameMode()
{
	DefaultPawnClass = AYuejiCharacter::StaticClass();
	HUDClass = AYuejiHUD::StaticClass();
}

void AYuejiGameMode::BeginPlay()
{
	Super::BeginPlay();
	EnsureWorld();
}

namespace
{
	bool HasActorWithTag(UWorld* World, const FName& Tag)
	{
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			if (It->ActorHasTag(Tag)) return true;
		}
		return false;
	}

	UStaticMesh* LoadRoomMesh(const TCHAR* Name)
	{
		// Interchange 导入后的真实资产路径：/Game/YuejiRoom/<Name>/StaticMeshes/<Name>.<Name>
		// 兼容旧的扁平路径 /Game/YuejiRoom/<Name>.<Name>
		FString Path = FString::Printf(TEXT("/Game/YuejiRoom/%s/StaticMeshes/%s.%s"), Name, Name, Name);
		UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *Path);
		if (!M)
		{
			Path = FString::Printf(TEXT("/Game/YuejiRoom/%s.%s"), Name, Name);
			M = LoadObject<UStaticMesh>(nullptr, *Path);
		}
		if (!M)
		{
			UE_LOG(LogTemp, Warning, TEXT("[Yueji] Missing mesh asset: %s"), *Path);
		}
		return M;
	}

	AStaticMeshActor* SpawnMeshActor(UWorld* World, UStaticMesh* Mesh, const FVector& Loc, const FRotator& Rot, const FName& Tag, bool bCollision)
	{
		if (!World || !Mesh) return nullptr;
		AStaticMeshActor* A = World->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), Loc, Rot);
		if (!A) return nullptr;
		A->SetMobility(EComponentMobility::Movable);
		UStaticMeshComponent* MC = A->GetStaticMeshComponent();
		MC->SetStaticMesh(Mesh);
		A->Tags.Add(Tag);
		if (bCollision)
		{
			MC->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
			MC->SetCollisionObjectType(ECC_WorldStatic);
			MC->SetCollisionResponseToAllChannels(ECR_Block);
			MC->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
			MC->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
			if (UBodySetup* BS = Mesh->GetBodySetup())
			{
				BS->CollisionTraceFlag = CTF_UseComplexAsSimple;
			}
			MC->RecreatePhysicsState();
			MC->SetGenerateOverlapEvents(false);
			A->SetActorHiddenInGame(true);
		}
		else
		{
			MC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
		return A;
	}

	APointLight* SpawnPointLight(UWorld* World, const FVector& Loc, float Intensity, float Radius, float Temp)
	{
		APointLight* L = World->SpawnActor<APointLight>(APointLight::StaticClass(), Loc, FRotator::ZeroRotator);
		if (L)
		{
			if (UPointLightComponent* C = Cast<UPointLightComponent>(L->GetLightComponent()))
			{
				C->SetMobility(EComponentMobility::Movable);
				C->SetIntensity(Intensity);
				C->SetAttenuationRadius(Radius);
				C->SetSourceRadius(4.f);
				C->SetTemperature(Temp);
				C->SetUseTemperature(true);
				C->SetCastShadows(true);
			}
		}
		return L;
	}
}

void AYuejiGameMode::EnsureWorld()
{
	UWorld* World = GetWorld();
	if (!World) return;

	// 1) 房间模型
	if (!HasActorWithTag(World, TEXT("YuejiRoom")))
	{
		SpawnMeshActor(World, LoadRoomMesh(TEXT("SM_YuejiRoom2")), FVector::ZeroVector, FRotator::ZeroRotator, TEXT("YuejiRoom"), false);
		UE_LOG(LogTemp, Log, TEXT("[Yueji] Room mesh spawned at runtime (map lacked it)."));
	}

	// 2) 碰撞代理
	if (!HasActorWithTag(World, TEXT("YuejiCollision")))
	{
		SpawnMeshActor(World, LoadRoomMesh(TEXT("SM_YuejiCollision")), FVector::ZeroVector, FRotator::ZeroRotator, TEXT("YuejiCollision"), true);
		UE_LOG(LogTemp, Log, TEXT("[Yueji] Collision proxies spawned at runtime (map lacked them)."));
	}

	// 3) 坐垫
	bool bHasCushion = false;
	for (TActorIterator<AYuejiInteractable> It(World); It; ++It)
	{
		bHasCushion = true;
		break;
	}
	if (!bHasCushion)
	{
		// Blender 米 -> UE 厘米：(x*100, -y*100, z*100)
		AYuejiInteractable* C = World->SpawnActor<AYuejiInteractable>(AYuejiInteractable::StaticClass(), FVector(-119.f, -372.f, 46.f), FRotator::ZeroRotator);
		if (C)
		{
			if (UStaticMesh* M = LoadRoomMesh(TEXT("SM_CushionRound")))
			{
				C->Mesh->SetStaticMesh(M);
			}
		}
		UE_LOG(LogTemp, Log, TEXT("[Yueji] Cushion spawned at runtime (map lacked it)."));
	}

	// 4) 出生点
	bool bHasPlayerStart = false;
	for (TActorIterator<APlayerStart> It(World); It; ++It)
	{
		bHasPlayerStart = true;
		break;
	}
	if (!bHasPlayerStart)
	{
		World->SpawnActor<APlayerStart>(APlayerStart::StaticClass(), FVector(10.f, -100.f, 96.f), FRotator(0.f, -90.f, 0.f));
		UE_LOG(LogTemp, Log, TEXT("[Yueji] PlayerStart spawned at runtime (map lacked it)."));
	}

	// 5) 灯光兜底（地图没灯才补）
	bool bHasAnyLight = false;
	for (TActorIterator<ALight> It(World); It; ++It)
	{
		bHasAnyLight = true;
		break;
	}
	if (!bHasAnyLight)
	{
		UE_LOG(LogTemp, Warning, TEXT("[Yueji] No lights in map - spawning fallback lighting."));
		if (ADirectionalLight* Sun = World->SpawnActor<ADirectionalLight>(ADirectionalLight::StaticClass(), FVector(0.f, 0.f, 400.f), FRotator(-35.f, 90.f, 0.f)))
		{
			if (UDirectionalLightComponent* C = Cast<UDirectionalLightComponent>(Sun->GetLightComponent()))
			{
				C->SetMobility(EComponentMobility::Movable);
				C->SetIntensity(3.0f);
				C->SetLightColor(FLinearColor(1.0f, 0.94f, 0.84f));
				C->SetCastShadows(true);
			}
		}
		if (ASkyLight* Sky = World->SpawnActor<ASkyLight>(ASkyLight::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator))
		{
			if (USkyLightComponent* C = Sky->GetLightComponent())
			{
				C->SetMobility(EComponentMobility::Movable);
				C->bRealTimeCapture = true;
				C->SetIntensity(1.0f);
				C->SetCaptureIsDirty();
			}
		}
		const FVector CeilSpots[] = {
			FVector(-55.f, -90.f, 258.f), FVector(55.f, -90.f, 258.f),
			FVector(-55.f, -235.f, 258.f), FVector(55.f, -235.f, 258.f),
			FVector(-55.f, -375.f, 258.f), FVector(55.f, -375.f, 258.f),
			FVector(-55.f, -515.f, 258.f), FVector(55.f, -515.f, 258.f),
			FVector(-55.f, -605.f, 258.f), FVector(55.f, -605.f, 258.f),
			FVector(-50.f, 90.f, 258.f), FVector(50.f, 90.f, 258.f),
			FVector(-50.f, 210.f, 258.f), FVector(50.f, 210.f, 258.f),
		};
		for (const FVector& P : CeilSpots)
		{
			SpawnPointLight(World, P, 320.f, 850.f, 3300.f);
		}
	}
}
