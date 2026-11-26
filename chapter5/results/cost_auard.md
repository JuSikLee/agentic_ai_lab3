입력 토큰: 48개
예산 확인: 예산 여부: $10.0000

AI 응답:  # 리스트(List) vs 튜플(Tuple) 차이

## 핵심 차이점

| 구분 | 리스트 (List) | 튜플 (Tuple) |
|------|--------------|-------------|
| 표기법 | 대괄호 `[ ]` | 소괄호 `( )` |
| 변경 가능 여부 | **가변(mutable)** | **불변(immutable)** |
| 속도 | 상대적으로 느림 | 상대적으로 빠름 |
| 메모리 사용 | 더 많이 사용 | 더 적게 사용 |
| 사용 메서드 | 다양함 (append, remove 등) | 제한적 (count, index만) |

## 1. 가변성 차이

```python
# 리스트: 수정 가능
my_list = [1, 2, 3]
my_list[0] = 100        # 가능
my_list.append(4)       # 가능
print(my_list)          # [100, 2, 3, 4]

# 튜플: 수정 불가능
my_tuple = (1, 2, 3)
my_tuple[0] = 100        # 에러! TypeError 발생
```

## 2. 생성 방법

```python
# 리스트
list1 = [1, 2, 3]
list2 = list()

# 튜플
tuple1 = (1, 2, 3)
tuple2 = ()
single = (1,)    # 요소가 1개면 콤마 필수!
```

## 3. 사용 가능한 메서드

```python
# 리스트는 다양한 메서드 지원
my_list = [1, 2, 3]
my_list.append(4)
my_list.remove(2)
my_list.sort()
my_list.reverse()

# 튜플은 제한적
my_tuple = (1, 2, 3)
my_tuple.count(1)   # 가능
my_tuple.index(2)   # 가능
# my_tuple.append(4)  # 불가능! 메서드 자체가 없음
```

## 언제 무엇을 사용할까?

### 리스트를 사용하는 경우
- 데이터가 자주 변경될 때
- 요소를 추가/삭제해야 할 때
```python
shopping_cart = ["사과", "바나나"]
shopping_cart.append("오렌지")
```

### 튜플을 사용하는 경우
- 데이터가 변하지 않아야 할 때 (좌표, 설정값 등)
- 딕셔너리의 키로 사용할 때 (리스트는 불가능!)
- 함수에서 여러 값을 반환할 때
```python
coordinates = (37.5665, 126.9780)  # 위도, 경도

def get_min_max(numbers):
    return min(numbers), max(numbers)  # 튜플 반환

# 딕셔너리 키로 사용 가능
location_dict = {(37.5665, 126.9780): "서울"}
```

## 성능 비교

```python
import timeit

# 튜플이 리스트보다 생성 속도가 빠름
print(timeit.timeit

이번 호출 비용: $0.010336
오늘 누적 비용: $0.010336
