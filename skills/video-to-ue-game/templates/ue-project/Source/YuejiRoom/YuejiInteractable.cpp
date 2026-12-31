#include "YuejiInteractable.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"

AYuejiInteractable::AYuejiInteractable()
{
	PrimaryActorTick.bCanEverTick = false;

	PickBox = CreateDefaultSubobject<UBoxComponent>(TEXT("PickBox"));
	PickBox->InitBoxExtent(FVector(18.f, 18.f, 4.2f));
	// 只参与「准星射线」查询（ECC_Visibility），不挡玩家走路；否则沙发上的坐垫会像一堵墙把人远远挡住。
	PickBox->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	PickBox->SetCollisionResponseToAllChannels(ECR_Ignore);
	PickBox->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	PickBox->SetGenerateOverlapEvents(false);
	PickBox->SetCanEverAffectNavigation(false);
	PickBox->SetHiddenInGame(true);
	PickBox->bVisualizeComponent = false;
	PickBox->ShapeColor = FColor(240, 190, 90);
	RootComponent = PickBox;

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(PickBox);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCanEverAffectNavigation(false);
	Mesh->SetRelativeLocation(FVector::ZeroVector);
	Mesh->CastShadow = true;
	Mesh->bCastDynamicShadow = true;

	Tags.Add(TEXT("YuejiCushion"));
}

float AYuejiInteractable::GetRestHeight() const
{
	// 坐垫几何半厚 3.5cm；支撑面之上留 1.1cm 的接触余量
	return 4.6f;
}

void AYuejiInteractable::SetHeld(bool bNowHeld)
{
	bHeld = bNowHeld;
	if (bHeld)
	{
		SetActorEnableCollision(false);
	}
	else
	{
		SetActorEnableCollision(true);
	}
}
