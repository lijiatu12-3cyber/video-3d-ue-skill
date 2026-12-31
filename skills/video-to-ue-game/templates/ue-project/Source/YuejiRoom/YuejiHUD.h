#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "YuejiHUD.generated.h"

class UTexture2D;
class AYuejiCharacter;

/**
 * 极简 HUD：顶部信息条、准星、交互提示、Toast 与鼠标释放提示。
 * 所有中文提示都是提前做好的 PNG 贴图（引擎默认字体不含中文）。
 */
UCLASS()
class YUEJIROOM_API AYuejiHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void BeginPlay() override;
	virtual void DrawHUD() override;

private:
	UTexture2D* LoadTex(const TCHAR* Path);
	void DrawTex(UTexture2D* Tex, float X, float Y, float W, float H, float Alpha = 1.f);
	UTexture2D* PickToastTex(const FString& Text) const;

	UPROPERTY()
	TObjectPtr<UTexture2D> TexHeader;
	UPROPERTY()
	TObjectPtr<UTexture2D> TexPromptPick;
	UPROPERTY()
	TObjectPtr<UTexture2D> TexPromptDrop;
	UPROPERTY()
	TObjectPtr<UTexture2D> TexToastPicked;
	UPROPERTY()
	TObjectPtr<UTexture2D> TexToastDropped;
	UPROPERTY()
	TObjectPtr<UTexture2D> TexToastWelcome;
	UPROPERTY()
	TObjectPtr<UTexture2D> TexToastBlocked;
	UPROPERTY()
	TObjectPtr<UTexture2D> TexToastAim;
	UPROPERTY()
	TObjectPtr<UTexture2D> TexEsc;

	float Scale = 1.f;
};
