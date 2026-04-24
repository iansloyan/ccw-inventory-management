<template>
  <div class="restock">
    <div class="page-header">
      <h2>{{ t('restock.title') }}</h2>
      <p>{{ t('restock.description') }}</p>
    </div>

    <div class="budget-input-card">
      <div class="budget-input-group">
        <label class="budget-label">{{ t('restock.budgetLabel') }}</label>
        <div class="input-wrapper">
          <span class="currency-prefix">{{ currencySymbol }}</span>
          <input
            v-model.number="budgetInput"
            type="number"
            min="0"
            step="100"
            :placeholder="t('restock.budgetPlaceholder')"
            class="budget-input"
            @keyup.enter="calculatePlan"
            :disabled="loading"
          />
        </div>
      </div>
      <button
        @click="calculatePlan"
        :disabled="loading || !budgetInput || budgetInput <= 0"
        class="calculate-button"
      >
        {{ loading ? t('common.loading') : t('restock.calculate') }}
      </button>
    </div>

    <div v-if="error" class="error">{{ error }}</div>

    <div v-if="!hasCalculated && !loading" class="no-budget-message">
      {{ t('restock.noBudget') }}
    </div>

    <div v-if="hasCalculated && result">
      <!-- Summary Stats -->
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t('restock.summaryBudget') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ formatNumber(result.budget) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restock.summaryAllocated') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ formatNumber(result.total_cost) }}</div>
        </div>
        <div :class="['stat-card', result.remaining_budget > 0 ? 'warning' : 'success']">
          <div class="stat-label">{{ t('restock.summaryRemaining') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ formatNumber(result.remaining_budget) }}</div>
        </div>
        <div class="stat-card info">
          <div class="stat-label">{{ t('restock.summaryItems') }}</div>
          <div class="stat-value">{{ result.items_count }}</div>
        </div>
      </div>

      <!-- Budget Utilization Bar -->
      <div class="card utilization-card">
        <div class="utilization-header">
          <span class="utilization-label">{{ t('restock.budgetUtilization') }}</span>
          <span class="utilization-percentage">{{ result.summary.budget_utilization.toFixed(1) }}%</span>
        </div>
        <div class="utilization-bar-container">
          <div
            :class="['utilization-bar', getUtilizationClass(result.summary.budget_utilization)]"
            :style="{ width: result.summary.budget_utilization + '%' }"
          ></div>
        </div>
      </div>

      <!-- Recommendations Table -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">
            {{ t('restock.planTitle') }} ({{ result.recommendations.length }} {{ t('inventory.skus') }})
          </h3>
        </div>

        <div v-if="result.recommendations.length === 0" class="no-items-message">
          {{ t('restock.budgetTooSmall') }}
        </div>

        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restock.table.priority') }}</th>
                <th>{{ t('restock.table.sku') }}</th>
                <th>{{ t('restock.table.itemName') }}</th>
                <th>{{ t('restock.table.category') }}</th>
                <th>{{ t('restock.table.warehouse') }}</th>
                <th>{{ t('restock.table.currentQty') }}</th>
                <th>{{ t('restock.table.reorderPoint') }}</th>
                <th>{{ t('restock.table.orderQty') }}</th>
                <th>{{ t('restock.table.unitCost') }}</th>
                <th>{{ t('restock.table.lineCost') }}</th>
                <th>{{ t('restock.table.status') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="(item, index) in result.recommendations"
                :key="item.sku"
              >
                <td><strong>{{ index + 1 }}</strong></td>
                <td><strong>{{ item.sku }}</strong></td>
                <td>
                  {{ translateProductName(item.name) }}
                  <span v-if="item.has_demand_forecast && item.demand_trend" class="demand-indicator">
                    <span :class="['badge', 'small', getDemandBadgeClass(item.demand_trend)]">
                      {{ item.demand_trend }}
                    </span>
                  </span>
                  <span v-if="item.has_backlog && item.backlog_shortage > 0" class="backlog-indicator">
                    <span class="badge small danger">{{ item.backlog_shortage }} backlog</span>
                  </span>
                </td>
                <td>{{ translateCategory(item.category) }}</td>
                <td>{{ translateWarehouse(item.warehouse) }}</td>
                <td>{{ item.current_quantity }}</td>
                <td>{{ item.reorder_point }}</td>
                <td><strong>{{ item.recommended_quantity }}</strong></td>
                <td>{{ currencySymbol }}{{ item.unit_cost.toFixed(2) }}</td>
                <td><strong>{{ currencySymbol }}{{ formatNumber(item.line_cost) }}</strong></td>
                <td>
                  <span :class="['badge', getStockStatusClass(item.stock_status)]">
                    {{ getStockStatusLabel(item.stock_status) }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Skipped Items Section -->
      <div v-if="result.skipped_items.length > 0" class="card skipped-section">
        <div class="card-header clickable" @click="showSkippedItems = !showSkippedItems">
          <h3 class="card-title">
            {{ t('restock.unfundedTitle') }} ({{ result.skipped_items.length }} {{ t('inventory.skus') }})
            <span class="additional-budget-info">
              - {{ t('restock.additionalBudgetNeeded') }}: {{ currencySymbol }}{{ formatNumber(additionalBudgetNeeded) }}
            </span>
          </h3>
          <svg
            class="toggle-icon"
            :class="{ rotated: showSkippedItems }"
            xmlns="http://www.w3.org/2000/svg"
            viewBox="0 0 20 20"
            fill="currentColor"
          >
            <path fill-rule="evenodd" d="M5.293 7.293a1 1 0 011.414 0L10 10.586l3.293-3.293a1 1 0 111.414 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 010-1.414z" clip-rule="evenodd" />
          </svg>
        </div>

        <div v-if="showSkippedItems" class="table-container skipped-table">
          <table>
            <thead>
              <tr>
                <th>{{ t('restock.table.sku') }}</th>
                <th>{{ t('restock.table.itemName') }}</th>
                <th>{{ t('restock.table.category') }}</th>
                <th>{{ t('restock.table.warehouse') }}</th>
                <th>{{ t('restock.table.currentQty') }}</th>
                <th>{{ t('restock.table.reorderPoint') }}</th>
                <th>{{ t('restock.table.orderQty') }}</th>
                <th>{{ t('restock.table.unitCost') }}</th>
                <th>{{ t('restock.table.lineCost') }}</th>
                <th>{{ t('restock.table.status') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="item in result.skipped_items"
                :key="item.sku"
              >
                <td><strong>{{ item.sku }}</strong></td>
                <td>
                  {{ translateProductName(item.name) }}
                  <span v-if="item.has_demand_forecast && item.demand_trend" class="demand-indicator">
                    <span :class="['badge', 'small', getDemandBadgeClass(item.demand_trend)]">
                      {{ item.demand_trend }}
                    </span>
                  </span>
                  <span v-if="item.has_backlog && item.backlog_shortage > 0" class="backlog-indicator">
                    <span class="badge small danger">{{ item.backlog_shortage }} backlog</span>
                  </span>
                </td>
                <td>{{ translateCategory(item.category) }}</td>
                <td>{{ translateWarehouse(item.warehouse) }}</td>
                <td>{{ item.current_quantity }}</td>
                <td>{{ item.reorder_point }}</td>
                <td><strong>{{ item.recommended_quantity }}</strong></td>
                <td>{{ currencySymbol }}{{ item.unit_cost.toFixed(2) }}</td>
                <td><strong>{{ currencySymbol }}{{ formatNumber(item.line_cost) }}</strong></td>
                <td>
                  <span :class="['badge', getStockStatusClass(item.stock_status)]">
                    {{ getStockStatusLabel(item.stock_status) }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'

export default {
  name: 'Restock',
  setup() {
    const { t, currentCurrency, translateProductName, translateWarehouse } = useI18n()
    const currencySymbol = computed(() => currentCurrency.value === 'JPY' ? '¥' : '$')
    const { selectedLocation, selectedCategory, getCurrentFilters } = useFilters()

    // State
    const loading = ref(false)
    const error = ref(null)
    const budgetInput = ref('')
    const result = ref(null)
    const hasCalculated = ref(false)
    const showSkippedItems = ref(false)

    // Computed
    const additionalBudgetNeeded = computed(() => {
      if (!result.value || !result.value.skipped_items.length) return 0
      return result.value.skipped_items.reduce((sum, item) => sum + item.line_cost, 0)
    })

    // Methods
    const calculatePlan = async () => {
      if (!budgetInput.value || budgetInput.value <= 0) return

      loading.value = true
      error.value = null

      try {
        const filters = getCurrentFilters()
        result.value = await api.getRestockRecommendations(budgetInput.value, {
          warehouse: filters.warehouse,
          category: filters.category
        })
        hasCalculated.value = true
        showSkippedItems.value = false
      } catch (err) {
        error.value = 'Failed to calculate restock plan: ' + err.message
        console.error('Restock calculation error:', err)
      } finally {
        loading.value = false
      }
    }

    const formatNumber = (value) => {
      return value.toLocaleString(undefined, {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
      })
    }

    const getUtilizationClass = (percentage) => {
      if (percentage >= 80) return 'high'
      if (percentage >= 50) return 'medium'
      return 'low'
    }

    const getStockStatusClass = (status) => {
      const statusMap = {
        'critical': 'danger',
        'low': 'warning',
        'adequate': 'warning'
      }
      return statusMap[status] || 'info'
    }

    const getStockStatusLabel = (status) => {
      const statusKeyMap = {
        'critical': 'restock.stockStatus.critical',
        'low': 'restock.stockStatus.low',
        'adequate': 'restock.stockStatus.adequate'
      }
      return t(statusKeyMap[status] || status)
    }

    const getDemandBadgeClass = (trend) => {
      const trendMap = {
        'increasing': 'increasing',
        'stable': 'stable',
        'decreasing': 'decreasing'
      }
      return trendMap[trend] || 'stable'
    }

    const translateCategory = (category) => {
      const categoryMap = {
        'Circuit Boards': t('categories.circuitBoards'),
        'Sensors': t('categories.sensors'),
        'Actuators': t('categories.actuators'),
        'Controllers': t('categories.controllers'),
        'Power Supplies': t('categories.powerSupplies')
      }
      return categoryMap[category] || category
    }

    // Watch for filter changes and recalculate if a budget exists
    watch([selectedLocation, selectedCategory], () => {
      if (hasCalculated.value && budgetInput.value > 0) {
        calculatePlan()
      }
    })

    return {
      t,
      currencySymbol,
      translateProductName,
      translateWarehouse,
      loading,
      error,
      budgetInput,
      result,
      hasCalculated,
      showSkippedItems,
      additionalBudgetNeeded,
      calculatePlan,
      formatNumber,
      getUtilizationClass,
      getStockStatusClass,
      getStockStatusLabel,
      getDemandBadgeClass,
      translateCategory
    }
  }
}
</script>

<style scoped>
.page-header {
  margin-bottom: 1.5rem;
}

.page-header h2 {
  margin-bottom: 0.25rem;
}

.page-header p {
  color: #64748b;
  font-size: 0.875rem;
}

.budget-input-card {
  background: white;
  border-radius: 10px;
  padding: 1.5rem;
  border: 1px solid #e2e8f0;
  margin-bottom: 1.5rem;
  display: flex;
  align-items: flex-end;
  gap: 1rem;
}

.budget-input-group {
  flex: 1;
  max-width: 400px;
}

.budget-label {
  display: block;
  font-size: 0.875rem;
  font-weight: 600;
  color: #475569;
  margin-bottom: 0.5rem;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.input-wrapper {
  position: relative;
  display: flex;
  align-items: center;
}

.currency-prefix {
  position: absolute;
  left: 1rem;
  font-size: 1.125rem;
  font-weight: 600;
  color: #64748b;
  pointer-events: none;
}

.budget-input {
  width: 100%;
  padding: 0.75rem 1rem 0.75rem 2.5rem;
  border: 2px solid #cbd5e1;
  border-radius: 8px;
  font-size: 1.125rem;
  font-weight: 600;
  color: #0f172a;
  transition: all 0.2s;
}

.budget-input:focus {
  outline: none;
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}

.budget-input:disabled {
  background: #f1f5f9;
  cursor: not-allowed;
}

.calculate-button {
  padding: 0.75rem 2rem;
  background: #3b82f6;
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 0.938rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
  white-space: nowrap;
}

.calculate-button:hover:not(:disabled) {
  background: #2563eb;
  box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3);
}

.calculate-button:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.no-budget-message {
  text-align: center;
  padding: 3rem 2rem;
  color: #94a3b8;
  font-size: 1rem;
  background: white;
  border-radius: 10px;
  border: 1px solid #e2e8f0;
}

.no-items-message {
  padding: 2rem;
  text-align: center;
  color: #94a3b8;
  font-size: 0.938rem;
}

.error {
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 1.5rem;
  font-size: 0.938rem;
}

.utilization-card {
  padding: 1.25rem 1.5rem;
}

.utilization-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.75rem;
}

.utilization-label {
  font-size: 0.875rem;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.utilization-percentage {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
}

.utilization-bar-container {
  height: 12px;
  background: #f1f5f9;
  border-radius: 6px;
  overflow: hidden;
}

.utilization-bar {
  height: 100%;
  transition: width 0.3s ease;
  border-radius: 6px;
}

.utilization-bar.high {
  background: linear-gradient(90deg, #10b981, #059669);
}

.utilization-bar.medium {
  background: linear-gradient(90deg, #f59e0b, #d97706);
}

.utilization-bar.low {
  background: linear-gradient(90deg, #ef4444, #dc2626);
}

.skipped-section {
  background: #fafafa;
  border-color: #d1d5db;
}

.skipped-section .card-header {
  cursor: pointer;
  user-select: none;
}

.skipped-section .card-header:hover {
  background: #f3f4f6;
}

.clickable {
  transition: background-color 0.15s ease;
}

.toggle-icon {
  width: 20px;
  height: 20px;
  color: #64748b;
  transition: transform 0.2s ease;
}

.toggle-icon.rotated {
  transform: rotate(180deg);
}

.additional-budget-info {
  font-size: 0.875rem;
  font-weight: 500;
  color: #64748b;
}

.skipped-table tbody tr {
  opacity: 0.7;
}

.skipped-table tbody tr:hover {
  opacity: 1;
}

.demand-indicator,
.backlog-indicator {
  margin-left: 0.5rem;
}

.badge.small {
  padding: 0.188rem 0.5rem;
  font-size: 0.688rem;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 1.25rem;
  margin-bottom: 1.5rem;
}

.stat-card {
  background: white;
  padding: 1.25rem;
  border-radius: 10px;
  border: 1px solid #e2e8f0;
  transition: all 0.2s ease;
}

.stat-card:hover {
  border-color: #cbd5e1;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
}

.stat-label {
  color: #64748b;
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 0.625rem;
}

.stat-value {
  font-size: 2.25rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
}

.stat-card.warning .stat-value {
  color: #ea580c;
}

.stat-card.success .stat-value {
  color: #059669;
}

.stat-card.info .stat-value {
  color: #2563eb;
}
</style>
