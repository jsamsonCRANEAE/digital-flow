#include "KoboBench.h"
// Unreal defines PI and check as macros; the core uses both as ordinary names.
#pragma push_macro("PI")
#pragma push_macro("check")
#undef PI
#undef check
#include "kobo/Bend.h"
#include "kobo/Shop.h"
#pragma pop_macro("check")
#pragma pop_macro("PI")

struct UKoboBench::FCore { std::unique_ptr<kobo::Bench> Bench; std::unique_ptr<kobo::Strip> Side; };
static std::string Std(const FString& S) { return std::string(TCHAR_TO_UTF8(*S)); }
static FString Ue(const std::string& S) { return FString(UTF8_TO_TCHAR(S.c_str())); }
static const kobo::Wood* FindWood(const std::string& Id) { for (const auto& W : kobo::woods()) if (Id == W.id) return &W; return nullptr; }

UKoboBench::UKoboBench() : Core(MakeUnique<FCore>()) { Core->Bench = std::make_unique<kobo::Bench>("sitka_spruce"); }
UKoboBench::~UKoboBench() = default;

void UKoboBench::NewBoard(const FString& WoodId) { if (FindWood(Std(WoodId))) Core->Bench = std::make_unique<kobo::Bench>(Std(WoodId)); }
bool UKoboBench::Plane(double X, double FromY, double ToY, double CutMm, int32 Strokes) { bool bOk = true; for (int32 I = 0; I < Strokes && bOk; ++I) bOk = Core->Bench->plane(X, FromY, ToY, CutMm / 1000.0); return bOk; }
bool UKoboBench::GlueBraces(const FString& Pattern) { return Core->Bench->brace(Std(Pattern)); }
bool UKoboBench::Carve(int32 Brace, double Along, double CutMm, double Reach) { return Core->Bench->carve(Brace, Along, CutMm / 1000.0, Reach); }
void UKoboBench::SetAir(double HumidityPercent, double Celsius) { Core->Bench->setAir(HumidityPercent, Celsius); }
void UKoboBench::RewindTo(int32 Step) { auto Earlier = std::make_unique<kobo::Bench>(Core->Bench->replay(Step)); Core->Bench = std::move(Earlier); }
double UKoboBench::CaliperMm(double X, double Y) { return Core->Bench->caliper(X, Y).value; }
TArray<double> UKoboBench::ModeFrequencies() { TArray<double> Out; for (double F : Core->Bench->modes().freq) Out.Add(F); return Out; }
TArray<float> UKoboBench::Tap(double HoldX, double HoldY, double X, double Y, double Seconds) { TArray<float> Out; for (float V : Core->Bench->tap(HoldX, HoldY, X, Y, Seconds)) Out.Add(V); return Out; }
TArray<FKoboAdvice> UKoboBench::Mentor() { TArray<FKoboAdvice> Out; for (const auto& A : Core->Bench->mentor()) { FKoboAdvice R; R.Severity = A.severity; R.What = Ue(A.what); R.Why = Ue(A.why); R.Fix = Ue(A.fix); Out.Add(R); } return Out; }

void UKoboBench::NewSide(const FString& WoodId, double ThicknessMm) { if (const kobo::Wood* W = FindWood(Std(WoodId))) Core->Side = std::make_unique<kobo::Strip>(*W, ThicknessMm / 1000.0); }
void UKoboBench::Soak(double Minutes) { if (Core->Side) Core->Side->soak(Minutes); }
void UKoboBench::HoldOnIron(double DeltaSeconds, double IronCelsius, double AlongMetres, double PullNewtons) { if (Core->Side) Core->Side->iron(DeltaSeconds, IronCelsius, AlongMetres, PullNewtons); }
TArray<FVector2D> UKoboBench::SideShape() { TArray<FVector2D> Out; if (Core->Side) for (const auto& P : Core->Side->shape()) Out.Add(FVector2D(P[0], P[1])); return Out; }
bool UKoboBench::SideCracked() const { return Core->Side && Core->Side->cracked(); }
