// 悦己阅读室 Demo · 极简 HUD 实现
#include "YuejiHUD.h"
#include "YuejiCharacter.h"

#include "Engine/Canvas.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"

void AYuejiHUD::BeginPlay()
{
	Super::BeginPlay();
	TexHeader = LoadTex(TEXT("/Game/UI/T_HudHeader.T_HudHeader"));
	TexPromptPick = LoadTex(TEXT("/Game/UI/T_HudPromptPick.T_HudPromptPick"));
	TexPromptDrop = LoadTex(TEXT("/Game/UI/T_HudPromptDrop.T_HudPromptDrop"));
	TexToastPicked = LoadTex(TEXT("/Game/UI/T_HudToastPicked.T_HudToastPicked"));
	TexToastDropped = LoadTex(TEXT("/Game/UI/T_HudToastDropped.T_HudToastDropped"));
	TexToastWelcome = LoadTex(TEXT("/Game/UI/T_HudToastWelcome.T_HudToastWelcome"));
	TexToastBlocked = LoadTex(TEXT("/Game/UI/T_HudToastBlocked.T_HudToastBlocked"));
	TexToastAim = LoadTex(TEXT("/Game/UI/T_HudToastAim.T_HudToastAim"));
	TexEsc = LoadTex(TEXT("/Game/UI/T_HudEsc.T_HudEsc"));
}

UTexture2D* AYuejiHUD::LoadTex(const TCHAR* Path)
{
	UTexture2D* Tex = LoadObject<UTexture2D>(nullptr, Path);
	if (!Tex)
	{
		UE_LOG(LogTemp, Warning, TEXT("[YuejiHUD] Missing UI texture: %s"), Path);
	}
	return Tex;
}

void AYuejiHUD::DrawTex(UTexture2D* Tex, float X, float Y, float W, float H, float Alpha)
{
	if (!Tex || !Canvas || Alpha <= 0.01f) return;
	Canvas->K2_DrawTexture(Tex, FVector2D(X, Y), FVector2D(W, H), FVector2D(0.f, 0.f), FVector2D(1.f, 1.f),
		FLinearColor(1.f, 1.f, 1.f, Alpha), EBlendMode::BLEND_Translucent, 0.f, FVector2D(0.f, 0.f));
}

UTexture2D* AYuejiHUD::PickToastTex(const FString& Text) const
{
	if (Text.Contains(TEXT("拿起"))) return TexToastPicked;
	if (Text.Contains(TEXT("放下"))) return TexToastDropped;
	if (Text.Contains(TEXT("欢迎"))) return TexToastWelcome;
	if (Text.Contains(TEXT("放不下"))) return TexToastBlocked;
	if (Text.Contains(TEXT("对准"))) return TexToastAim;
	return nullptr;
}

void AYuejiHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Canvas) return;

	AYuejiCharacter* C = Cast<AYuejiCharacter>(GetOwningPawn());
	if (!C) return;

	const float W = (float)Canvas->SizeX;
	const float H = (float)Canvas->SizeY;
	Scale = H / 1080.f;
	const float CX = W * 0.5f;
	const float CY = H * 0.5f;

	// 顶部信息条（左上）
	DrawTex(TexHeader, 24.f * Scale, 20.f * Scale, 980.f * Scale, 136.f * Scale, 0.97f);

	// 准星
	const bool bCanPick = C->CanPickNow();
	const bool bHolding = C->IsHolding();
	const bool bReleased = C->IsCursorReleased();
	if (!bReleased)
	{
		const FLinearColor Col = bCanPick
			? FLinearColor(1.0f, 0.72f, 0.24f, 1.0f)
			: FLinearColor(1.0f, 1.0f, 1.0f, 0.92f);
		const float Gap = (bCanPick ? 8.5f : 6.5f) * Scale;
		const float Len = (bCanPick ? 11.0f : 8.0f) * Scale;
		const float Thick = (bCanPick ? 2.6f : 2.0f) * Scale;
		Canvas->K2_DrawLine(FVector2D(CX - Gap - Len, CY), FVector2D(CX - Gap, CY), Thick, Col);
		Canvas->K2_DrawLine(FVector2D(CX + Gap, CY), FVector2D(CX + Gap + Len, CY), Thick, Col);
		Canvas->K2_DrawLine(FVector2D(CX, CY - Gap - Len), FVector2D(CX, CY - Gap), Thick, Col);
		Canvas->K2_DrawLine(FVector2D(CX, CY + Gap), FVector2D(CX, CY + Gap + Len), Thick, Col);
		Canvas->K2_DrawLine(FVector2D(CX, CY), FVector2D(CX, CY), (bCanPick ? 3.6f : 2.6f) * Scale, Col);
		if (bCanPick)
		{
			// 可拾取时画一个细圆环
			const int32 Segs = 28;
			const float R = 19.f * Scale;
			FVector2D Prev(CX + R, CY);
			for (int32 i = 1; i <= Segs; ++i)
			{
				const float A = (float)i / (float)Segs * 2.f * PI;
				const FVector2D P(CX + FMath::Cos(A) * R, CY + FMath::Sin(A) * R);
				Canvas->K2_DrawLine(Prev, P, 1.6f * Scale, Col);
				Prev = P;
			}
			// 圆环上方的小字提示用底色：在准星下方放"拿起"提示条
		}
	}

	// 底部交互提示
	if (!bReleased)
	{
		const float PW = 500.f * Scale;
		const float PH = 78.f * Scale;
		const float PY = H - 128.f * Scale;
		if (bHolding)
		{
			DrawTex(TexPromptDrop, CX - PW * 0.5f, PY, PW, PH, 0.98f);
		}
		else if (bCanPick)
		{
			DrawTex(TexPromptPick, CX - PW * 0.5f, PY, PW, PH, 0.98f);
		}
	}

	// Toast（顶部居中，带淡出）
	const float Remain = C->GetToastRemaining();
	if (Remain > 0.f)
	{
		if (UTexture2D* T = PickToastTex(C->GetToastText()))
		{
			const float Alpha = FMath::Clamp(Remain / 0.35f, 0.f, 1.f);
			const float TW = (float)T->GetSurfaceWidth() * Scale;
			const float TH = (float)T->GetSurfaceHeight() * Scale;
			const float Slide = (1.f - Alpha) * 10.f * Scale;
			DrawTex(T, CX - TW * 0.5f, 40.f * Scale - Slide, TW, TH, Alpha);
		}
	}

	// 鼠标释放提示
	if (bReleased)
	{
		const float EW = 760.f * Scale;
		const float EH = 64.f * Scale;
		DrawTex(TexEsc, CX - EW * 0.5f, CY + 56.f * Scale, EW, EH, 0.96f);
	}
}
