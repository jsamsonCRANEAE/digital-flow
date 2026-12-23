// The soundboard bench and the bending iron as one Blueprint component.
#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "KoboBench.generated.h"

USTRUCT(BlueprintType)
struct FKoboAdvice
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadOnly, Category = "Kobo") int32 Severity = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Kobo") FString What;
	UPROPERTY(BlueprintReadOnly, Category = "Kobo") FString Why;
	UPROPERTY(BlueprintReadOnly, Category = "Kobo") FString Fix;
};

UCLASS(ClassGroup = (Kobo), meta = (BlueprintSpawnableComponent))
class KOBO_API UKoboBench : public UActorComponent
{
	GENERATED_BODY()
public:
	UKoboBench();
	virtual ~UKoboBench() override;

	// Soundboard. Positions in metres from the neck end on the centreline, y negative toward the tail.
	UFUNCTION(BlueprintCallable, Category = "Kobo|Board") void NewBoard(const FString& WoodId);
	UFUNCTION(BlueprintCallable, Category = "Kobo|Board") bool Plane(double X, double FromY, double ToY, double CutMm, int32 Strokes);
	UFUNCTION(BlueprintCallable, Category = "Kobo|Board") bool GlueBraces(const FString& Pattern);
	UFUNCTION(BlueprintCallable, Category = "Kobo|Board") bool Carve(int32 Brace, double Along, double CutMm, double Reach);
	UFUNCTION(BlueprintCallable, Category = "Kobo|Board") void SetAir(double HumidityPercent, double Celsius);
	UFUNCTION(BlueprintCallable, Category = "Kobo|Board") void RewindTo(int32 Step);
	UFUNCTION(BlueprintPure, Category = "Kobo|Board") double CaliperMm(double X, double Y);
	UFUNCTION(BlueprintCallable, Category = "Kobo|Board") TArray<double> ModeFrequencies();
	UFUNCTION(BlueprintCallable, Category = "Kobo|Board") TArray<float> Tap(double HoldX, double HoldY, double X, double Y, double Seconds);
	UFUNCTION(BlueprintCallable, Category = "Kobo|Board") TArray<FKoboAdvice> Mentor();

	// Sides on the iron
	UFUNCTION(BlueprintCallable, Category = "Kobo|Side") void NewSide(const FString& WoodId, double ThicknessMm);
	UFUNCTION(BlueprintCallable, Category = "Kobo|Side") void Soak(double Minutes);
	UFUNCTION(BlueprintCallable, Category = "Kobo|Side") void HoldOnIron(double DeltaSeconds, double IronCelsius, double AlongMetres, double PullNewtons);
	UFUNCTION(BlueprintCallable, Category = "Kobo|Side") TArray<FVector2D> SideShape();
	UFUNCTION(BlueprintPure, Category = "Kobo|Side") bool SideCracked() const;

private:
	struct FCore;                    // keeps the standard-library core out of every other Unreal file
	TUniquePtr<FCore> Core;
};
